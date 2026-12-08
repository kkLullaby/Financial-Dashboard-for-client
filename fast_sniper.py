from datetime import datetime, timedelta
from http.client import HTTPException
import json
from math import isfinite
import os
import re
from stat import S_IMODE
import tempfile
import time
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import pandas as pd

try:
    from pytdx.hq import TdxHq_API
except ImportError:
    TdxHq_API = None

# ==========================================
# 1. 动态路径配置 (彻底解决本地与云端路径切换问题)
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

# 读取雷达脚本生成的本地 json
HOT_POOL_PATH = os.path.join(DATA_DIR, "sector_radar.json")
# 狙击手最终生成的分析数据
MARKET_DATA_PATH = os.path.join(DATA_DIR, "fast_sniper_data.json")

TDX_SERVERS = [
    {'name': '上证云成都电信一', 'ip': '218.6.170.47', 'port': 7709},
    {'name': '上证云北京联通一', 'ip': '123.125.108.14', 'port': 7709},
    {'name': '上海电信主站Z1', 'ip': '180.153.18.170', 'port': 7709},
]

# 新浪行情接口超时设置
SINA_TIMEOUT = 3
TDX_TIMEOUT = 2
MARKET_ZONE = ZoneInfo("Asia/Shanghai")
SINA_ENDPOINT = "https://hq.sinajs.cn/list="
SINA_HEADERS = {"Referer": "https://finance.sina.com.cn", "User-Agent": "Mozilla/5.0"}


def read_sina_text(symbols, timeout):
    request = Request(SINA_ENDPOINT + symbols, headers=SINA_HEADERS)
    with urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise OSError(f"HTTP {response.status}")
        maximum = 256 * 1024
        body = response.read(maximum + 1)
    if len(body) > maximum:
        raise ValueError("新浪行情响应超出大小限制")
    return body.decode("gbk", errors="replace")


def format_tdx_code(symbol):
    if not isinstance(symbol, str):
        return None
    match = re.fullmatch(r"(sz|sh|bj)?([0-9]{6})", symbol.strip().lower())
    if not match:
        return None
    prefix, code = match.groups()
    scopes = {"sz": ("00", "30", "15", "16"), "sh": ("60", "68", "5"), "bj": ("4", "8", "92")}
    market = next((name for name, starts in scopes.items() if code.startswith(starts)), None)
    if market is None or (prefix is not None and prefix != market):
        return None
    return {"sz": 0, "sh": 1, "bj": 2}[market], code


def normalize_quote(quote, source):
    price = float(quote["price"])
    last_close = float(quote["last_close"])
    volume = float(quote["vol"])
    buy_volume = float(quote.get("b_vol", 0))
    if (not all(isfinite(x) for x in (price, last_close, volume, buy_volume))
            or price <= 0 or last_close <= 0 or volume < 0 or buy_volume < 0):
        raise ValueError("行情数值无效")
    return {
        "market": quote["market"], "code": quote["code"], "name": quote.get("name") or "",
        "price": price, "last_close": last_close, "vol": volume, "b_vol": buy_volume,
        "quote_source": source, "quote_timestamp": quote.get("quote_timestamp"),
    }


def parse_sina_quotes(body, expected, now):
    """Bind responses to the requested market/code and the current Shanghai date."""
    results = {}
    duplicates = set()
    for line in body.splitlines():
        match = re.fullmatch(r'\s*var hq_str_((?:sz|sh)[0-9]{6})="([^"]*)";?\s*', line)
        if not match:
            continue
        key = format_tdx_code(match[1])
        if key not in expected or key in duplicates:
            continue
        if key in results:
            duplicates.add(key)
            del results[key]
            continue
        fields = match[2].split(",")
        if len(fields) < 32:
            continue
        try:
            timestamp = datetime.strptime(fields[30] + " " + fields[31], "%Y-%m-%d %H:%M:%S").replace(
                tzinfo=MARKET_ZONE)
            if timestamp.date() != now.date() or timestamp > now + timedelta(seconds=5):
                continue
            results[key] = normalize_quote({
                "market": key[0], "code": key[1], "name": fields[0],
                "last_close": fields[2], "price": fields[3], "vol": float(fields[8]) / 100,
                "quote_timestamp": timestamp.isoformat(),
            }, "sina")
        except (TypeError, ValueError):
            continue
    return results


def get_sina_quotes(keys):
    # The existing HTTP adapter supports Shanghai and Shenzhen. Never send a
    # Beijing stock as a Shenzhen symbol.
    supported = [key for key in keys if key[0] in (0, 1)]
    if len(supported) != len(keys):
        print(f"新浪备用源不支持的市场标的：{len(keys) - len(supported)} 只")
    results = {}
    for offset in range(0, len(supported), 30):
        batch = supported[offset:offset + 30]
        symbols = [("sh" if market == 1 else "sz") + code for market, code in batch]
        try:
            body = read_sina_text(",".join(symbols), SINA_TIMEOUT)
            results.update(parse_sina_quotes(body, set(batch), datetime.now(MARKET_ZONE)))
        except (HTTPException, OSError, ValueError) as error:
            print(f"新浪批次 {offset // 30 + 1} 请求失败：{type(error).__name__}")
    return results


def get_tdx_quotes(keys):
    if TdxHq_API is None:
        print("通达信依赖不可用")
        return {}
    api = TdxHq_API(auto_retry=False)
    try:
        for server in TDX_SERVERS:
            try:
                if api.connect(server["ip"], server["port"], time_out=TDX_TIMEOUT):
                    break
                print(f"通达信连接失败：{server['name']}")
            except Exception as error:
                print(f"通达信连接失败：{server['name']}（{type(error).__name__}）")
            try:
                api.disconnect()
            except (AttributeError, OSError) as error:
                print(f"通达信连接清理失败：{type(error).__name__}")
        else:
            return {}

        results = {}
        for offset in range(0, len(keys), 80):
            batch = keys[offset:offset + 80]
            expected = set(batch)
            try:
                quotes = api.get_security_quotes(batch) or []
            except Exception as error:
                print(f"通达信批次 {offset // 80 + 1} 请求失败：{type(error).__name__}")
                break
            if not quotes:
                print(f"通达信批次 {offset // 80 + 1} 未返回行情")
                break
            duplicates = set()
            for quote in quotes:
                try:
                    key = quote["market"], quote["code"]
                    if type(key[0]) is not int or key not in expected or key in duplicates:
                        continue
                    if key in results:
                        duplicates.add(key)
                        del results[key]
                        continue
                    results[key] = normalize_quote(quote, "tdx")
                except (KeyError, TypeError, ValueError):
                    continue
        return results
    finally:
        try:
            api.disconnect()
        except (AttributeError, OSError) as error:
            print(f"通达信连接清理失败：{type(error).__name__}")


def get_macro_data():
    start_time = time.time()
    codes = "fx_susdcnh,hf_GC,hf_CL,nf_T0,nf_TL0"
    
    macro_result = {}
    for attempt in range(3):
        try:
            str_lines = read_sina_text(codes, timeout=2).splitlines()
            
            for line in str_lines:
                if not line or '=' not in line: continue
                name_part, data_part = line.split('=')
                code = name_part.split('_')[-1]
                data_fields = data_part.strip('";').split(',')
                try:
                    price = 0.0
                    pre_close = 0.0
                    if code == 'susdcnh':
                        price = float(data_fields[1])
                        pre_close = float(data_fields[5])
                        key = 'USD/CNH'
                    elif code in ['GC', 'CL']:
                        price = float(data_fields[0])
                        pre_close = float(data_fields[7])
                        key = f'Global_{code}'
                    elif code in ['T0', 'TL0']:
                        latest_price = float(data_fields[3]) if len(data_fields) > 3 else 0.0
                        pre_close = float(data_fields[0]) if len(data_fields) > 0 else 0.0
                        price = latest_price if latest_price > 0 else pre_close
                        key = f'CN_Bond_{code}'
                    else:
                        continue
                    if pre_close > 0:
                        pct_chg = (price - pre_close) / pre_close * 100
                    else:
                        pct_chg = 0.0
                    sign = "↑" if pct_chg > 0 else ("↓" if pct_chg < 0 else "-")
                    if 'susdcnh' in code:
                        formatted_str = f"{price:.4f} ({sign} {pct_chg:+.2f}%)"
                    else:
                        formatted_str = f"{price:.3f} ({sign} {pct_chg:+.2f}%)"
                    macro_result[key] = formatted_str
                except Exception as e:
                    pass
            elapsed = (time.time() - start_time) * 1000
            print(f"✅ 宏观指标获取完成，耗时: {elapsed:.2f} ms")
            break
        except Exception as e:
            if attempt < 2:
                time.sleep(0.5)
            else:
                pass
    return macro_result

def main():
    start_time = time.time()
    
    mode = os.environ.get("FAST_SNIPER_QUOTE_MODE", "tdx-first")
    if mode not in ("tdx-first", "sina-only"):
        print("无效 FAST_SNIPER_QUOTE_MODE，使用 tdx-first 或 sina-only")
        return 1

    # --- 步骤 1: 瞬间加载预设池 ---
    try:
        with open(HOT_POOL_PATH, 'r', encoding='utf-8') as f:
            hot_pool = json.load(f)
    except (OSError, ValueError) as error:
        print(f"读取雷达名单失败：{type(error).__name__}")
        return 1
        
    # 安全提取数据，防止 key 不存在
    candidates = hot_pool.get("candidate_stocks", [])
    # 兼容新格式({"code": xxx, "name": xxx})和旧格式("xxx")
    candidates = [row.get("code") if isinstance(row, dict) else row for row in candidates]
    my_stocks = hot_pool.get('my_stocks', [])
    news = hot_pool.get('news', '')

    # ⚠️ 候选池为空（雷达成份股接口维护中）时，用当日涨停板股票作紧急替代监控池
    if not candidates:
        zt_details = hot_pool.get('market_summary', {}).get('top_zt_sector_details', {})
        zt_codes = []
        for stocks in zt_details.values():
            for s in stocks:
                code = str(s.get('code', '')).zfill(6)
                if code.startswith(('60', '68')):
                    zt_codes.append('sh' + code)
                elif code.startswith(('00', '30')):
                    zt_codes.append('sz' + code)
                elif code.startswith(('4', '8', '9')):
                    zt_codes.append('bj' + code)
        if zt_codes:
            candidates = list(dict.fromkeys(zt_codes))  # 去重保序
            print(f"⚠️ 候选池为空，回落至当日涨停板股票 {len(candidates)} 只作为监控池")

    holding_keys = {format_tdx_code(code) for code in my_stocks}
    query_list = list(dict.fromkeys(format_tdx_code(code) for code in candidates + my_stocks))
    if not query_list or None in query_list:
        print("股票池为空或缺少明确的股票市场代码")
        return 1

    quotes = get_tdx_quotes(query_list) if mode == "tdx-first" else {}
    missing = [key for key in query_list if key not in quotes]
    if missing:
        print(f"通过新浪 HTTPS 读取 {len(missing)} 只缺少行情的股票")
        fallback = get_sina_quotes(missing)
        quotes.update({key: fallback[key] for key in missing if key in fallback})
    missing = [key for key in query_list if key not in quotes]
    if missing:
        print(f"行情不齐：{len(quotes)}/{len(query_list)} 只。保留上一份名单及更新时间。")
        return 1

    macro_data = get_macro_data()
    # --- 步骤 4: Pandas 内存极速过滤 ---
    df = pd.DataFrame([quotes[key] for key in query_list])
    
    df['pct_chg'] = df.apply(
        lambda row: (row['price'] - row['last_close']) / row['last_close'] * 100 if row['last_close'] > 0 else 0, 
        axis=1
    )
    def restore_code(row):
        if row['market'] == 1:
            prefix = 'sh'
        elif row['market'] == 2:
            prefix = 'bj'
        else:
            prefix = 'sz'
        return f"{prefix}{row['code']}"
        
    df['stock_code'] = df.apply(restore_code, axis=1)
    df['is_holding'] = [(market, code) in holding_keys for market, code in query_list]
    
    # 计算主动买盘占比 (Sina数据b_vol=0，使用默认50)
    df['buy_vol_ratio'] = df.apply(
        lambda row: (row['b_vol'] / row['vol'] * 100) if row['vol'] > 0 and row.get('b_vol', 0) > 0 else 50.0, 
        axis=1
    )
    
    df['buy_vol_ratio_estimated'] = (df['vol'] <= 0) | (df['b_vol'] <= 0)

    # 硬逻辑过滤
    mask_holding = df['is_holding'] == True
    # 候选股额外要求：实时涨跌幅 > 3%（排除假强股），买盘比 >= 50.0 (修复新浪备用数据被团灭的BUG)
    mask_filtered = (df['is_holding'] == False) & (df['vol'] > 0) & (df['buy_vol_ratio'] >= 50.0) & (df['pct_chg'] > 3.0)
    
    df_final = df[mask_holding | mask_filtered]
    
    # --- 步骤 5: 数据组装与落盘 ---
    export_cols = ['stock_code', 'price', 'pct_chg', 'vol', 'buy_vol_ratio', 'is_holding',
                   'quote_source', 'quote_timestamp', 'buy_vol_ratio_estimated']
    if 'name' in df_final.columns:
        export_cols.append('name')
        
    result = {
        "timestamp": time.time(),
        "quote_mode": mode,
        "quotes_requested": len(query_list),
        "quotes_from_sina": sum(row["quote_source"] == "sina" for row in quotes.values()),
        "macro_indicators": macro_data,
        "news_catalyst": news,
        "valid_targets": df_final[export_cols].to_dict(orient='records')
    }
    
    # Publish only after all requested identities have a quote and serialization succeeds.
    tmp_path = None
    try:
        try:
            mode_bits = S_IMODE(os.stat(MARKET_DATA_PATH).st_mode)
        except FileNotFoundError:
            mask = os.umask(0)
            os.umask(mask)
            mode_bits = 0o666 & ~mask
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=os.path.dirname(MARKET_DATA_PATH),
                                         prefix=".fast_sniper.", delete=False) as file:
            tmp_path = file.name
            os.fchmod(file.fileno(), mode_bits)
            json.dump(result, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.flush()
            os.fsync(file.fileno())
        os.replace(tmp_path, MARKET_DATA_PATH)
    except (OSError, ValueError, TypeError) as error:
        print(f"写入失败：{error}")
        return 1
    finally:
        if tmp_path is not None:
            try:
                os.unlink(tmp_path)
            except FileNotFoundError:
                pass
            except OSError as error:
                print(f"清理临时文件失败：{error}")

    elapsed = time.time() - start_time
    print(f"名单已写入：{len(df_final)} 只，{elapsed:.2f} 秒")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
