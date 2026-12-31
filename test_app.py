import os,unittest
from unittest.mock import AsyncMock,patch
os.environ.pop('DATABASE_URL',None)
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
    def test_hundred_projects(self):
        from zipfile import ZipFile
        from io import BytesIO
        self.assertEqual(len(a.ideas),100)
        self.assertEqual(len(set(a.source(i) for i in a.ideas)),100)
        for idea in a.ideas:
            src=a.source(idea)
            rules=a.check(src)
            self.assertIn(idea['name'], rules['/start'])
            with ZipFile(BytesIO(a.archive(src))) as z:
                self.assertEqual(set(z.namelist()),{'bot.py','reply.py','start.cmd','README.txt','controls.py'})
                self.assertEqual(a.check(z.read('reply.py').decode()),rules)
                compile(z.read('bot.py'),'bot.py','exec')
    async def test_ideas(self):
        async def send(t):
            return (await a.manage({'from':{'id':19},'text':t}))[0]
        self.assertIn('Anime',await send('/ideas'))
        self.assertIn('/bot_100',await send('/sahifa_10'))
        self.assertIn('/bot_11',await send('/find do‘kon'))
        self.assertIn('/kod_100',await send('/bot_100'))
        await send('/yarat_11')
        self.assertIn('Do‘kon',a.pending[19][1])
        await send('/cancel')
    async def test_public_build(self):
        import httpx
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=a.app),base_url='https://test') as c:
            self.assertEqual(len((await c.get('/studio')).json()['ideas']),100)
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
        idea=dict(a.ideas[1]);idea['buttons']=idea['buttons'][:2]
        a.publish(7,b,a.source(idea),('@old','test'))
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
