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
