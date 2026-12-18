import os,socket,json,uuid
from pathlib import Path
home=Path(os.environ.get("LOCALAPPDATA",Path.home()))/"Learning Studio"
def number(v):
    if not str(v).isascii() or not str(v).isdigit() or not 1<=int(v)<=65535:raise ValueError("请输入 1–65535 的整数端口")
    return int(v)
def get(key):
    p=home/(key+'.port')
    return number(p.read_text().strip()) if p.exists() else dict(reader=19510,model=19500)[key]
def endpoint(value=None):
    return f"http://127.0.0.1:{number(value) if value is not None else get('model')}/v1/"
def save(key,value):
    value=number(value)
    if value==get('reader' if key=='model' else 'model'):raise ValueError('阅读器与模型不能使用同一端口')
    if key=='reader':
        with socket.socket() as sock:sock.bind(('127.0.0.1',value))
    home.mkdir(exist_ok=True,parents=True)
    tmp=home/uuid.uuid4().hex
    tmp.write_text(str(value))
    tmp.replace(home/(key+'.port'))
if __name__=='__main__':
    print('当前阅读器端口',get('reader'),'，模型端口',get('model'))
    while True:
        v=input('输入新阅读器端口（默认 19510，直接回车退出）：').strip()
        if not v:break
        try:save('reader',v)
        except (ValueError,OSError) as e:print('端口不可用：',e);continue
        print('已保存。关闭旧服务，再运行 Start.cmd 打开',endpoint(v)[:-3]);break
