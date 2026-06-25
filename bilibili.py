# API文档 https://github.com/SocialSisterYi/bilibili-API-collect
# 所有API格式：api.bilibili.com/x/{cmd}?{params}，有GET和POST
# 均返回json {code: num, message: str, ttl = 1, data: obj}
# data 键值若存在则为返回数据主体，否则是该api不返回数据

# 本library使用方式：
# api(cmd, method = 'GET', **params)
#   返回 data 部分，若返回 None 表示不存在 data 部分
#   返回 False 表示多次重试失败
# 用 get_json(url, method, params), download(url, file) 从任何网站获取数据
# 后面的 parse_xxx() dump_xxx() 等工具可在B站特有格式和通用格式间互相转换

# 【常见参数】
# mid=uid; tid=rid=分区号, 见cv12357091（是不是改名了？）;
# ps=page size; pn=page number; order=排序方式;


from typing import Any, Iterable
from functools import wraps
from pathlib import Path
import re
import json
import time

#import requests
#
#session = requests.Session()
#
#def retry(func):
#    @wraps(func)
#    def wrapper(*args, **kw_args):
#        time.sleep(0.1)
#        for delay in range(1, 21, 2):
#            try: return func(*args, **kw_args)
#            except requests.exceptions.RequestException as e:
#                print(f'\t{e}. Retry after {delay} seconds.')
#                time.sleep(delay)
#        return False
#    return wrapper
#
#@retry
#def get_json(url: str, method: str = 'GET', params={}) -> dict:
#    # Note: to read json from file, import json and use json.load(open('xx', encoding='utf-8'))
#    return session.request(method, url, params=params).json()
#
#@retry
#def download_file(url: str, file: Path) -> None:
#    with session.get(url, stream=True) as r:
#        with open(file, 'wb') as fd:
#            for chunk in r.iter_content(chunk_size=4*1024*1024):
#                fd.write(chunk)
#
#def api(cmd: str, method: str = 'GET', **params) -> dict:
#    r = get_json(f'https://api.bilibili.com/x/{cmd}', method, params)
#    if r['code'] != 0:
#        print(f"API Error: [{r['code']}] {r['message']}")
#    return r['data'] if 'data' in r else None

def to_filename(name: str) -> str:
    for a, b in zip('/\\:*?"<>|', '--：`？“《》-'):
        name = name.replace(' '+a+' ', b).replace(a+' ', b).replace(' '+a, b).replace(a, b)
    return name


# bcc字幕格式：{ ..., body: [ {from:, to:, location:, content:} ,...] }
# 参考 https://zhuanlan.zhihu.com/p/100035740

# 我的内部数据格式：[(from, to, content)]
Subtitle = list[tuple[float, float, str]]
SubtitleIterable = Iterable[tuple[float, float, str]]

def parse_bcc(bcc: dict) -> SubtitleIterable:
    return ((float(line['from']), float(line['to']), line['content']) for line in bcc['body'])

def dump_bcc(sub: SubtitleIterable) -> dict:
    return {
        "font_size":0.4,"font_color":"#FFFFFF","background_alpha":0.5,"background_color":"#9C27B0","stroke":"none",
        "body": list({"from": fr, "to": to, "location": 2, "content": content} for fr, to, content in sub)
    }

class BccEncoder(json.JSONEncoder):
    EXPAND_KEYS = ("body",)

    def encode(self, o):
        if isinstance(o, dict):
            items = o.items()
            if not any(key in self.EXPAND_KEYS for key, value in items):
                return super().encode(o)

            items = list(items)
            result, last = '{\n', 0
            for i, (key, value) in enumerate(items):
                if key in self.EXPAND_KEYS:
                    if last != i: # non-expand keys
                        result += super().encode(dict(items[last:i]))[1:-1] + ',\n'
                    last = i + 1

                    if key in ("pages", "list"):
                        result = result.removesuffix('\n')
                    content = (super() if key == "data" else self).encode(value)
                    result += f'"{key}":{content},\n'

            if last != len(items): # non-expand keys
                result += super().encode(dict(items[last:]))[1:-1] + ',\n'
            return result.removesuffix(',\n') + '\n}'
        elif isinstance(o, list):
            return '[\n' + ',\n'.join(map(self.encode, o)) + '\n]'
        else:
            return super().encode(o)

bcc_encoder = BccEncoder(ensure_ascii=False, separators=(',', ':'))
def pretty_bcc(bcc: dict) -> str:
    return bcc_encoder.encode(bcc)


def dump_txt(sub: SubtitleIterable) -> str:
    lines = []
    last = -1.
    for fr, to, content in sub:
        if fr - last > 0.1 and last != -1.:
            lines.append(f'')
        lines.append(content)
        last = to
    return '\n'.join(lines)

def dump_lrc(sub: SubtitleIterable) -> str:
    lines = []
    last = -1.
    for fr, to, content in sub:
        if fr - last > 0.1 and last != -1.:
            lines.append(f'[{last//60:02.0f}:{last%60:06.3f}] ')
        lines.append(f'[{fr//60:02.0f}:{fr%60:06.3f}] {content}')
        last = to
    return '\n'.join(lines)

def dump_srt(sub: SubtitleIterable) -> str:
    # srt不保留字幕中间的空行，所以我们用re.sub自动在每个空行添加一个空格
    return '\n\n'.join(f'''{i+1}
{fr//3600:02.0f}:{fr//60%60:02.0f}:{fr//1%60:02.0f},{fr%1*1000:03.0f} --> {to//3600:02.0f}:{to//60%60:02.0f}:{to//1%60:02.0f},{to%1*1000:03.0f}
{re.sub(r"(?m)^$", " ", content)}'''
        for i, (fr, to, content) in enumerate(sub))

