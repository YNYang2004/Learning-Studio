from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess,sys,os,socket,threading
from flask import Flask
from werkzeug.serving import make_server
import studio
with TemporaryDirectory() as tmp:
 env=dict(os.environ,LOCALAPPDATA=tmp)
 studio.ports.home=Path(tmp)/'Learning Studio'
 app=Flask('mock')
 @app.get('/v1/models')
 def models():return dict(data=[dict(id='test-model')])
 @app.post('/v1/chat/completions')
 def reply():return dict(choices=[dict(message=dict(content='test-answer'))])
 srv=make_server('127.0.0.1',0,app)
 threading.Thread(target=srv.serve_forever,daemon=True).start()
 with socket.socket() as free:
  free.bind(('127.0.0.1',0))
  target=free.getsockname()[1]
 result=subprocess.run(['cmd.exe','/c','ChangePort.bat'],input=f'{srv.server_port}\n{target}\n\n'.encode(),env=env,capture_output=True,timeout=8)
 assert studio.ports.get('reader')==target,result.stdout
 studio.port=target
 client=studio.app.test_client()
 def call(op):
  origin=f'http://127.0.0.1:{target}'
  return client.post('/api',base_url=origin,headers={'Origin':origin},json=dict(op=op,value=srv.server_port,text='test',anchor='test')).get_json()
 assert call('testModel')['model']=='test-model'
 assert call('saveModel')['ok']
 assert call('ask')['answer']=='test-answer'
 srv.shutdown()
 print('BAT occupied/free + model API PASS')
