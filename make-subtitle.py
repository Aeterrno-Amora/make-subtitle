import sys
import bilibili as bili
# import json

# 使用方式：python make-subtitle.py path/to/your/xxx.txt （省略.txt后缀也可以）
# 把 xxx.txt 按下述格式解析，生成字幕，以你指定的格式输出
# 输出格式在代码最底下修改
name = ' '.join(sys.argv[1:]) if len(sys.argv) > 1 else input("输入txt文件：").strip()
name = name.removeprefix('"').removesuffix('"').removesuffix('.txt')

# 格式说明（详见README）
# 整个文件中所有时间戳使用beat格式：
#   x,y 表示 x 小节又 y 拍，中间用英文逗号隔开
#   必须给出 x 的值，而逗号和 y 都可以省略，默认为0
#   x 可以是负数，y 可以是小数或分数甚至算式
#   （例如 42,1+2/3 表示将第42小节第2拍切分成三连音其中第3个音的时间戳）
#   小节数和拍数从0或1开始数都可以，只要保持整个文件一致即可
#
# 文件格式
# 第一行包含4个数 bpm n m offset，以空格隔开，含义如下
#   每分钟有bpm个四分音符
#   n个四分音符为一拍（可以是小数或分数，例如拍号15/16可以用 n=1/4, m=15 来表示）
#   每小节m拍
#   offset是符合beat格式的时间戳，设定视频的0:00从哪一拍开始
#   （输入文件中的offset这一时间戳将等价于输出文件中的0s）
# 随后每行形如 beat<tab>content，中间以一个tab隔开
#   不包含tab的行将视为注释并被忽略
#   对包含tab的行，首个tab之前的部分视为 beat，之后的部分视为 content
#   若 beat 为空，形如 <tab>content，则本行与上一行的 content 拼接起来形成多行字幕
#   若有 beat，则它标记的是 content 的开始时间戳
#   content 完全为空的字幕不会写入，因此一行 beat<tab> 仅标记上一条字幕的结束时间
#   整个文件最后应有一行 beat<tab>，标记最后一条字幕的结束时间

with open(name+'.txt', encoding='utf-8') as txt:
    bpm, n, m, offset = next(txt).split()
    bpm, n, m = float(bpm), eval(n), float(m)
    fr, fr_beat, content = 0., offset, ''

    def parse(beat):
        x, _, y = beat.partition(',')
        x, y = float(x), eval(y) if y else 0
        return 60. / bpm * n * (x * m + y)
    offset = parse(offset)

    sub = []
    for i, line in enumerate(txt):
        line = line.removesuffix('\n')
        beat, tab, lyrics = line.partition('\t')
        if not tab:  # comment
            continue
        if not beat:  # continuation
            content += '\n' + lyrics
        else:  # update timestamp
            to = parse(beat) - offset
            if content:  # end a non-empty subtitle
                if fr > to:
                    print('Warning: timestamp {fr_beat} before {beat}')
                sub.append((fr, to, content))
            fr, fr_beat, content = to, beat, lyrics

# 可选择多种格式输出
# with open(name+'.bcc', 'w', encoding='utf-8') as f:
#     f.write(bili.pretty_bcc(bili.dump_bcc(sub)))  # b站CC字幕
with open(name+'.srt', 'w', encoding='utf-8') as f:
    f.write(bili.dump_srt(sub))  # srt字幕
# with open(name+'.lrc', 'w', encoding='utf-8') as f:
#     f.write(bili.dump_lrc(sub))  # lrc歌词
# with open(name+'_out.txt', 'w', encoding='utf-8') as f:
#     f.write(bili.dump_txt(sub))  # 纯歌词文本

input("Done.")
