import re, json, sys
n, date = sys.argv[1], sys.argv[2]
t = open(f'/Users/isaac/projects/verdict-kr/work/upload/v3_q{n}_meta.txt').read()
title = re.search(r'\[제목\]\n(.+)', t).group(1).strip()
desc = t.split('[설명]', 1)[1].split('[고정 댓글]', 1)[0].strip('\n')
print('var R = await up(%s, %s, %s, %s, %s); console.log(JSON.stringify(R));' % (
    json.dumps(f'./files/v3_q{n}.mp4'), json.dumps(f'./files/cover_q{n}.jpg'),
    json.dumps(title, ensure_ascii=False), json.dumps(desc, ensure_ascii=False), json.dumps(date)))
