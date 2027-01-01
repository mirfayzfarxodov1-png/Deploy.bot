import os,unittest
from unittest.mock import AsyncMock,patch
for key in ('DATABASE_URL','NEON_DATABASE_URL','BACKUP_DATABASE_URL','RECOVERY_DATABASE_URL'):os.environ.pop(key,None)
os.environ.pop('RENDER',None)
os.environ.pop('DATA_KEY',None)
os.environ.update(DB_PATH=':memory:',BOT_TOKEN='')
import app as a
a.vault=a.Fernet(a.Fernet.generate_key())
class Tests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        a.init()
        a.pending.clear(); a.codes.clear(); a.sessions.clear(); a.limits.clear()
        mock=patch.object(a,"bind",AsyncMock()); mock.start(); self.addCleanup(mock.stop)
    async def test_telegram(self):
        async def send(t):
            return (await a.manage({'from':{'id':7},'message_id':1,'text':t}))[0]
        await send('Botni serverga chiqarish')
        with patch.object(a,'api',AsyncMock(side_effect=[True,{'id':111111,'username':'examplebot'},{'url':''}])):
            await send('111111:'+'x'*35)
        self.assertIn('v1',await send(a.template('Anime')))
        b=111111
        a.answer(b,7,'/add Film | Film 1')
        a.answer(b,8,'/save test')
        await send('/update_111111')
        self.assertIn('v2',await send(a.template('Kino')))
        self.assertIn('Kino',a.answer(b,8,'/start'))
        self.assertEqual(a.answer(b,8,'film'),'Film 1')
        self.assertEqual(a.answer(b,8,'/list'),'test')
        self.assertNotEqual(a.answer(b,7,'/list'),'test')
        self.assertFalse(a.listing(8))
        with self.assertRaises(ValueError): a.publish(8,b,a.template('FAQ'))
        with self.assertRaises(ValueError): a.publish(7,b,'import os')
        self.assertEqual(a.listing(7)[0]['v'],2)
        await send('/toggle_111111')
        self.assertEqual(a.listing(7)[0]['state'],'To‘xtagan')
    def test_reject(self):
        for s in ['import os','while True: pass','def reply(text): return open("x")',a.template('Test')+'\nprint(1)']:
            with self.assertRaises(ValueError): a.check(s)
    async def test_panel(self):
        import httpx,time
        with patch.object(a,'master','fake'),patch.object(a,'site','https://test'):
            a.codes['abc']=(42,time.time()+60)
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a.app),base_url='https://test',headers={'Origin':'https://test'}) as c:
                self.assertEqual((await c.post('/api',json={'op':'list'})).status_code,401)
                for expected in (200,401):
                    self.assertEqual((await c.post('/api',json={'op':'login','code':'abc'})).status_code,expected)
                with patch.object(a,'identify',AsyncMock(return_value=(222222,('@web','test')))):
                    r=await c.post('/api',json={'op':'save','token':'test','src':a.template('Kino')})
                    self.assertEqual(r.json()[0]['v'],1)
                r=await c.post('/api',json={'op':'save','id':222222,'src':a.template('Anime')})
                self.assertEqual(r.json()[0]['v'],2)
                self.assertNotIn('token',r.json()[0])
    async def test_video_backup(self):
        b=333333
        a.publish(77,b,a.template('Anime'),('@demo','secret'))
        msg={'from':{'id':77},'caption':'/add Kino 1','video':{'file_id':'sample'}}
        await a.child(b,'secret',msg)
        a.answer(b,88,'/save kerak')
        blob=a.backup(b,77)
        with self.assertRaises(ValueError): a.backup(b,88)
        with self.assertRaises(ValueError): a.restore(b,77,'bad')
        a.answer(b,77,'/del Kino 1')
        a.answer(b,88,'/forget kerak')
        a.restore(b,77,blob)
        self.assertEqual(a.answer(b,88,'/list'),'kerak')
        with patch.object(a,'api',AsyncMock()) as mock:
            await a.child(b,'secret',{'from':{'id':88},'text':'Kino 1'})
            mock.assert_awaited_once_with('secret','sendVideo',chat_id=88,video='sample',caption='Kino 1')
    async def test_signed_webhook(self):
        import httpx
        with patch.object(a,'master','fake'),patch.object(a,'secret','k'*40),patch.object(a,'api',AsyncMock()) as mock:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a.app),base_url='https://test') as c:
                data={'update_id':55,'message':{'chat':{'type':'private','id':14},'from':{'id':14},'text':'/start'}}
                self.assertEqual((await c.post('/tg/0',json=data)).status_code,403)
                for _ in range(2):
                    r=await c.post('/tg/0',json=data,headers={'X-Telegram-Bot-Api-Secret-Token':a.hook_secret(0)})
                    self.assertEqual(r.status_code,200)
                self.assertEqual(mock.await_count,1)
                self.assertTrue((await c.get('/healthz')).json()['ok'])
    async def test_reject_secrets(self):
        with self.assertRaises(ValueError): a.check(a.template('111111:'+'z'*35))
    def test_ten_projects(self):
        from zipfile import ZipFile
        from io import BytesIO
        self.assertEqual(len(a.ideas),10)
        self.assertEqual(len(set(a.source(i) for i in a.ideas)),10)
        with a.runtime.workers():
            for idea in a.ideas:
                src=a.source(idea)
                with self.subTest(title=idea['name']):
                    a.review_project(src,False)
                    self.assertIn(idea['name'],a.runtime.execute(src,'/start',{})[0])
                    with ZipFile(BytesIO(a.archive(src))) as z:
                        self.assertEqual(set(z.namelist()),{'bot.py','reply.py','start.cmd','README.txt','controls.py','requirements.txt','runtime.py','telegram_api/client.py','telegram_api/models.py','telegram_api/__init__.py','telegram_api/LICENSE.txt'})
                        self.assertEqual(src,z.read('reply.py').decode())
                        compile(z.read('bot.py'),'bot.py','exec')
                        self.assertGreater(a.sdk_export.source_lines({n:z.read(n).decode() for n in z.namelist()}),10000)

    async def test_ten_flows(self):
        cases=[([0,'Atlas',2,3,'9',1],'9 qism'),([0,'sherlock',3,5,'4',4],'4/5'),
               ([0,'1 3','2 1',2,'2',4,'Akmal, Toshkent'],'24000'),
               ([0,'1 2',4,'Olib ketish 11:15'],'70000'),
               ([0,'1','28.12','14:30','Akmal @test'],'14:30'),
               ([0,'a','c','b','a','b','c',1],'6/6'),
               ([0,'50000 ish',1,'20000 taksi',2],'30000'),
               ([0,'! Dars',2,'1',4],'1/1'),
               ([0,'river = daryo',2,'kitob',3],'1 / 1'),
               ([0,'Otgan kunlar = 400',3,'100'],'25%')]
        with a.runtime.workers(),patch.object(a,'api',AsyncMock(return_value=True)) as mail:
            for index,(commands,result) in enumerate(cases):
                item=a.ideas[index]
                with self.subTest(title=item['name']):
                    bot=index+300
                    a.publish(141+index,bot,a.source(item),('@example','fake'))
                    async def send(text):
                        if type(text)==int:text=item['buttons'][text][0]
                        return await a.child(bot,'fake',dict(text=text,**{'from':dict(id=45)}))
                    for command in commands:msg=await send(command)
                    self.assertIn(result,msg)
                    if index in (2,3,4):
                        mail.reset_mock()
                        self.assertIn('yetkazildi',await send('/tasdiq'))
                        await send('/tasdiq')
                        mail.assert_awaited_once()
                        self.assertIn(result,mail.await_args.kwargs['text'])
                    if index==1:self.assertIn('Sherlock',await send('/find sherlock'))

    async def test_mini_app(self):
        import httpx,json,time,urllib.parse,hmac,hashlib
        def signed(date):
            d=dict(user=json.dumps({'id':47}),auth_date=str(date),query_id='abc')
            body='\n'.join(k+'='+d[k] for k in sorted(d))
            d['hash']=hmac.new(hmac.digest(b'WebAppData',b'fake','sha256'),body.encode(),hashlib.sha256).hexdigest()
            return urllib.parse.urlencode(d)
        with patch.object(a,'site','https://test'),patch.object(a,'master','fake'):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a.app),base_url='https://test',headers={'origin':'https://test'}) as c:
                mini=await c.get('/mini')
                self.assertIn('telegram-web-app.js',mini.text)
                self.assertNotIn('telegram-web-app.js',(await c.get('/')).text)
                now=int(time.time())
                for bad in (signed(now-900),signed(now).replace('47','48'),signed(now)+'&user=x'):
                    self.assertEqual((await c.post('/mini/session',json=dict(initData=bad))).status_code,401)
                sid=(await c.post('/mini/session',json=dict(initData=signed(now)))).json()['session']
                result=await c.post('/api',json={'op':'threads'},headers={'x-mini-session':sid})
                self.assertEqual(result.json()['uid'],'47')

    async def test_template_chat(self):
        async def send(text):return (await a.manage({'from':{'id':73},'text':text}))[0]
        self.assertIn('/ai_3',await send('/bot_3'))
        self.assertIn('v1',await send('/ai_3'))
        self.assertIn('PRODUCTS',await send('/kod'))
        self.assertIn('Do‘kon',await send('/tarix'))
        self.assertIn('Mini App',await send('/app'))

    async def test_telegram_history(self):
        async def send(t,uid=77):return (await a.manage({'from':{'id':uid},'text':t}))[0]
        result=dict(answer='Tayyor',code=a.source(a.ideas[1]))
        with patch.object(a,'client',None,create=True),patch.object(a.intelligence,'KEY','test'),patch.object(a,'send_code',AsyncMock(return_value=True)),patch.object(a.intelligence,'chat',AsyncMock(side_effect=[dict(answer='x',code='def reply(:'),result,dict(answer='ok',code='')])) as gen:
            self.assertIn('tuzatildi',await send('/ai kino bot'))
            self.assertEqual(gen.await_count,2)
            a.pending.clear()
            listing=await send('/tarix')
            self.assertIn('kino bot',listing)
            action=next(s for s in listing.splitlines() if s.startswith('/davom_'))
            with self.assertRaises(ValueError):await send(action,88)
            self.assertIn('Tayyor',await send(action))
            self.assertIn('/v_1',await send('/versiyalar'))
            self.assertIn('tanlandi',await send('/v_1'))
            self.assertIn('BUTTONS',await send('/kod'))
            self.assertIn('ok',await send('Savolim bor'))
            self.assertEqual(gen.await_args.args[3],result['code'])
            self.assertEqual(len(gen.await_args.args[2]),2)
            uid='77'
            key=a.studio_threads(77,dict(op='threads'))['items'][0]['key']
            data=a.studio_threads(77,dict(op='thread',uid=uid,key=key))['data']
            self.assertEqual(len(data['chat']),4)
            self.assertIn('reply.py',data['versions'][0]['files'])

    async def test_ideas(self):
        async def send(t):
            return (await a.manage({'from':{'id':19},'text':t}))[0]
        self.assertIn('Anime',await send('/ideas'))
        self.assertIn('/bot_10',await send('/sahifa_10'))
        self.assertIn('/bot_3',await send('/find do‘kon'))
        self.assertIn('/kod_10',await send('/bot_10'))
        await send('/yarat_3')
        self.assertIn('Do‘kon',a.pending[19][1])
        await send('/cancel')
    async def test_public_build(self):
        import httpx
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a.app),base_url='https://test') as c:
            self.assertEqual(len((await c.get('/studio')).json()['ideas']),10)
            self.assertEqual((await c.post('/build',json={'src':'import os','zip':True})).status_code,400)
            r=await c.post('/build',json={'src':a.source(a.ideas[0]),'zip':True})
            self.assertTrue(r.content.startswith(b'PK'))
            self.assertEqual((await c.get('/assets/app.js')).status_code,200)
    async def test_catalog_access(self):
        import httpx,time
        b=444444
        a.publish(414,b,a.source(a.ideas[0]),('@catalog','fake'))
        a.sessions['a']=(414,time.time()+100)
        with patch.object(a,'site','https://test'),patch.object(a,'master','fake'):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a.app),base_url='https://test',headers={'origin':'https://test'},cookies={'__Host-bm':'a'}) as c:
                r=await c.post('/api',json=dict(op='put',id=b,key='Kitob',value='Bir'))
                self.assertEqual(r.json()[0]['key'],'kitob')
                self.assertEqual(a.answer(b,888,'Kitob'),'Bir')
                self.assertEqual((await c.post('/api',json=dict(op='history',id=b))).json()[0]['v'],1)
                a.sessions['a']=(413,time.time()+100)
                for op in ['put','remove','history','catalog']:
                    r=await c.post('/api',json=dict(op=op,id=b,key='Kitob',value='Ikki'))
                    self.assertEqual(r.status_code,400)
                self.assertEqual(a.answer(b,888,'Kitob'),'Bir')
    def test_stateful_python(self):
        b=667772
        src='BUTTONS = ["Count"]\ndef reply(text,state):\n    state["n"]=state.get("n",0)+1\n    return str(state["n"])'
        a.publish(8,b,src,('@new','test'))
        self.assertEqual(a.answer(b,8,'/start'),'1')
        self.assertEqual(a.answer(b,91,'/start'),'1')
        a.publish(8,b,src)
        self.assertEqual(a.answer(b,8,'Count'),'2')
        self.assertEqual(a.keys(src)[0],'Count')
        self.assertTrue(a.archive(src).startswith(b'PK'))
    def test_guards(self):
        for src in ['import os\ndef reply(t):return "ok"','def reply(t):return open("data")','def reply(t):\n while True: pass','def reply(t):return 42']:
            with self.assertRaises(ValueError): a.validate(src)
    def test_adapters(self):
        for code in ['@bot.message_handler(commands=["start"])\ndef welcome(m): bot.reply_to(m,"OK")','@dp.message(CommandStart())\nasync def greet(m): await m.answer("OK")']:
            self.assertEqual(a.runtime.execute(code,'/start',{})[0],'OK')
    async def test_subscriptions(self):
        b=777711
        a.publish(7,b,a.template('Kino'),('@kino','test'))
        def m(u,t): return {'from':{'id':u},'text':t}
        with patch.object(a,'api',AsyncMock(return_value={'status':'administrator'})):
            await a.child(b,'token',m(7,'/kanal @kanal'))
            await a.child(b,'token',m(7,'/admin_add 8'))
        with patch.object(a,'api',AsyncMock(return_value={'status':'left'})):
            self.assertIn('t.me/kanal',await a.child(b,'token',m(9,'/start')))
            self.assertIn('qo‘shildi',await a.child(b,'token',m(8,'/add Title | abc')))
            self.assertIn('Faqat',await a.child(b,'token',m(8,'/kanal_del @kanal')))
            self.assertNotIn('abc',await a.child(b,'token',m(9,'Title')))
        with patch.object(a,'api',AsyncMock(return_value={'status':'member'})):
            self.assertIn('Kino',await a.child(b,'token',m(9,'/tekshir')))
            self.assertEqual('abc',await a.child(b,'token',m(9,'Title')))
        with patch.object(a,'api',AsyncMock(side_effect=ValueError('offline'))):
            with self.assertRaises(ValueError): await a.child(b,'token',m(9,'Title'))
        with self.assertRaises(ValueError): await a.set_controls(b,8,[],[])
        a.publish(7,b,a.template('Test'))
        self.assertEqual(a.config(b)['channels'],['@kanal'])
    async def test_program_preview(self):
        import httpx
        code='def reply(text,state):\n state["i"]=state.get("i",0)+1\n return text+str(state["i"])'
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a.app),base_url='https://test') as c:
            data=(await c.post('/build',json={'src':code})).json()
            self.assertEqual(data['msg'],'/start1')
            r=await c.post('/build',json={'src':data['src'],'state':data['state'],'text':'Test'})
            self.assertEqual(r.json()['msg'],'Test2')
            self.assertEqual((await c.get('/assets/infer.js')).status_code,200)
    async def test_threads(self):
        import httpx,time
        a.sessions['ok']=(44,time.time()+30)
        with patch.object(a,'master','fake'),patch.object(a,'site','https://test'):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a.app),base_url='https://test',headers={'origin':'https://test'},cookies={'__Host-bm':'ok'}) as c:
                key='a'*32
                data=dict(chat=[dict(role='user',content='Kino qidiruv')],versions=[dict(src='pass',files={'reply.py':'pass'})],draft='admin')
                async def call(op,uid='44',**args):
                    return await c.post('/api',json=dict(op=op,key=key,uid=uid,**args))
                self.assertEqual((await call('saveThread',rev=0,data=data)).json()['rev'],1)
                self.assertEqual((await call('saveThread',rev=0,data=data)).status_code,409)
                self.assertEqual((await call('thread')).json()['data'],data)
                self.assertEqual((await call('threads')).json()['items'][0]['title'],'Kino qidiruv')
                self.assertEqual((await call('saveThread',rev=1,data=data)).json()['rev'],2)
                self.assertEqual((await call('saveThread',rev=1,data=data)).status_code,409)
                data['draft']='123456:'+('x'*35)
                self.assertEqual((await call('saveThread',rev=2,data=data)).status_code,400)
                a.sessions['ok']=(55,time.time()+30)
                self.assertEqual((await call('threads')).json()['items'],[])
                self.assertEqual((await call('thread')).status_code,403)
                self.assertEqual((await call('thread','55')).status_code,404)
                a.sessions.clear()
                self.assertEqual((await call('threads')).status_code,401)
    async def test_settings(self):
        import httpx,time
        b=712345
        a.publish(44,b,a.template('Kino'),('@cinema','demo'))
        a.sessions['ok']=(44,time.time()+30)
        with patch.object(a,'master','fake'),patch.object(a,'site','https://test'),patch.object(a,'api',AsyncMock(return_value={'status':'administrator'})):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a.app),base_url='https://test',headers={'origin':'https://test'},cookies={'__Host-bm':'ok'}) as c:
                v=await c.post('/api',json={'op':'configure','id':b,'admins':[12],'channels':['@movies']})
                self.assertEqual(v.json()['admins'],[12])
                a.sessions['ok']=(12,time.time()+40)
                self.assertEqual((await c.post('/api',json={'op':'configure','id':b,'admins':[],'channels':[]})).status_code,400)
    async def test_cloud_fallback(self):
        import httpx
        src='def reply(text,state):\n    return text.upper()'
        headers=[]
        def serve(request):
            headers.append(request.url.path)
            if len(headers)==1:return httpx.Response(404,json={})
            return httpx.Response(200,json={'choices':[{'message':{'content':src}}]})
        with patch.object(a.intelligence,'KEY','local-test'):
            async with httpx.AsyncClient(transport=httpx.MockTransport(serve)) as c:
                result=await a.intelligence.generate(c,'A text echo bot')
                self.assertEqual(a.runtime.execute(result,'salom',{})[0],'SALOM')
                self.assertEqual(len(headers),2)
    async def test_old_kino(self):
        b=123345
        src='def reply(text):\n    if text == "/start": return "Kino"\n    if text == "🎞 Film topish": return "Film"\n    if text == "🍿 Kechki tanlov": return "Kino"\n    return "Xato"'
        a.publish(7,b,src,('@old','test'))
        async def send(t):
            return await a.child(b,'fake',{'from':{'id':8},'text':t})
        self.assertIn('nom',await send('/find'))
        self.assertIn('Tavsiya',await send('/random'))
        self.assertIn('Tavsiya',await send('😂 Komediya'))
        a.answer(b,7,'/add Tungi safar | Film 1')
        await send('🎞 Film topish')
        self.assertEqual(await send('safar'),'Film 1')
        for item in a.ideas:
            self.assertGreaterEqual(len(a.keys(a.source(item))),12)
    async def test_chat_context(self):
        import httpx,json
        def serve(request):
            messages=json.loads(request.content)['messages']
            assert 'eski' in str(messages) and 'reply' in str(messages)
            return httpx.Response(200,json={'choices':[{'message':{'content':json.dumps({'answer':'Tushunarli','code':''})}}]})
        with patch.object(a.intelligence,'KEY','test'):
            async with httpx.AsyncClient(transport=httpx.MockTransport(serve)) as c:
                res=await a.intelligence.chat(c,'ha',[{'role':'user','content':'eski'}],a.template('Kino'))
                self.assertFalse(res['code'])
    def test_advanced_flows(self):
        cases=[
            (1,[0,'Atlas',7,'3',2,2,2],'Tugatdingiz'),
            (2,[0,'sherlock',6],'Ko‘rilgan filmlar · 1'),
            (3,[0,'1 3',6,'1 2'],'16000'),
            (3,[8,'4000'],'Ruchka'),
            (4,[0,'1 3',8,'4'],'26250'),
            (5,[0,'2','15.01','12:30','Aziz',5,'16:30','Bobur'],'16:30'),
            (6,[0,'a','c','b','a','b','c',4],'6/6'),
            (7,[6,'20000',1,'7200 taom'],'12800'),
            (8,[0,'Test',6,'1 Yangi',5],'Yangi'),
            (9,[5,'kitob'],'book'),
            (9,[2,'tree',6],'book — kitob'),
            (10,[0,'Kitob = 310',3,'100',6,'25'],'9')]
        with a.runtime.workers():
            for number,steps,expected in cases:
                item=a.ideas[number-1]
                with self.subTest(item=item['name'],steps=steps):
                    texts=[item['buttons'][x][0] if type(x)==int else x for x in steps]
                    state={}
                    for step in texts:
                        answer,state=a.runtime.execute(item['src'],step,state)
                    self.assertIn(expected,answer)
    def test_sdk(self):
        from pathlib import Path
        import tempfile,sys
        with tempfile.TemporaryDirectory() as tmp:
            for name,body in a.sdk_export.sdk_files().items():
                path=Path(tmp)/name
                path.parent.mkdir(exist_ok=True)
                path.write_text(body,encoding="utf-8")
            sys.path.insert(0,tmp)
            try:
                from telegram_api import Telegram
                from telegram_api.models import User, InlineKeyboardButton, InlineKeyboardMarkup
                tg=Telegram(lambda method,**args:(method,args))
                value=User.from_dict({'id':1,'is_bot':False,'first_name':'A'}).as_dict()
                self.assertEqual(value['is_bot'],False)
                markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text='A',callback_data='a')]])
                name,args=tg.send_message(chat_id=1,text='B',reply_markup=markup)
                self.assertEqual(name,'sendMessage')
                self.assertEqual(args['reply_markup']['inline_keyboard'][0][0]['callback_data'],'a')
                self.assertEqual(tg.get_me(),('getMe',{}))
            finally:sys.path.pop(0)
    def test_trials(self):
        src=a.ideas[5]['src']
        self.assertEqual(a.check_flows(src,[dict(inputs=['/start'],contains='Test')]),1)
        with self.assertRaises(ValueError):a.check_flows(src,[dict(inputs=['/start'],contains='XYZ')])
    def test_backup_integrity(self):
        import recovery
        snap=recovery.snapshot(a.storage.db)
        cipher=a.vault
        a.publish(7,12345,a.template('Kino'),('@x','demo'))
        self.assertNotEqual(snap,recovery.snapshot(a.storage.db))
        data=recovery.snapshot(a.storage.db)
        packed=cipher.encrypt(recovery.zlib.compress(recovery.encode(data)))
        self.assertEqual(recovery.decode(packed,cipher),data)
        from cryptography.fernet import InvalidToken
        with self.assertRaises(InvalidToken):recovery.decode(packed,a.Fernet(a.Fernet.generate_key()))
