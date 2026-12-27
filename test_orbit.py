import json
import tempfile
import threading
import unittest
from contextlib import closing
from datetime import date, timedelta
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch
import app


class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = patch.object(app, 'DATA', Path(temp.name))
        home.start()
        self.addCleanup(home.stop)
        app.initialize()

    def change(self, action, **data):
        with closing(app.connect()) as db, db:
            app.update(db, dict(action=action, **data))
            return app.state(db)

    def send(self, text):
        return self.change('chat', text=text)['messages'][-1]['body']

    def test_persistence(self):
        self.send('Remember that I love coffee')
        app.initialize()
        self.assertIn('I love coffee', self.send('What do you remember about me?'))
        self.assertEqual(self.change('clear')['messages'], [])
        self.assertIn('coffee', self.send('Search for coffee'))

    def test_dates_and_plan(self):
        self.send('Add a task: study NLP today')
        tomorrow = str(date.today() + timedelta(days=1))
        self.assertIn(tomorrow, self.send('Task: phone call tomorrow'))
        plan = self.send('Plan my day')
        self.assertIn('study NLP', plan)
        self.assertNotIn('phone call',plan)
        self.change('toggle',id=1)
        self.assertNotIn('study NLP',self.send('Show my tasks'))

    def test_bad_date(self):
        with self.assertRaises(ValueError):
            self.send('Task: Travel 2027-02-31')
        self.assertEqual(self.change('clear')['items'],[])

    def test_notes(self):
        self.send('Note: Learn Python')
        self.change('save',id=1,kind='note',body='Review SQL')
        self.assertEqual(self.send('Show my notes'),'• Review SQL')
        self.assertFalse(self.change('delete',id=1)['items'])

    def test_unavailable(self):
        self.assertIn('command mode',self.send('Explain softmax'))
        with patch('assistant.ollama',side_effect=OSError):
            self.assertEqual(app.models(),[])
            with self.assertRaises(ValueError):
                self.change('settings',name='Test',model='missing')

    def test_local_model_contract(self):
        def fake(path,data=None):
            if path=='tags':
                return {'models':[{'name':'fake'},{'name':'other:cloud'}]}
            self.assertEqual(path,'chat')
            self.assertFalse(data['stream'])
            self.assertIn('coffee',data['messages'][0]['content'])
            return {'message':{'content':'Task: This should never be executed'}}
        with patch('assistant.ollama',side_effect=fake):
            self.assertEqual(app.models(),['fake'])
            self.change('settings',name='Test',model='fake')
            self.send('Remember that I love coffee')
            result=self.change('chat',text='Suggest a drink')
            self.assertEqual(result['messages'][-1]['source'],'AI')
            self.assertEqual(len(result['items']),1)

    def test_http(self):
        with app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler) as server:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            address='127.0.0.1:'+str(server.server_port)
            def request(path,payload=None,origin='http://'+address):
                conn=HTTPConnection(address,timeout=3)
                conn.request('POST' if payload else 'GET',path,json.dumps(payload) if payload else None,
                             {'Content-Type':'application/json','Origin':origin})
                response=conn.getresponse()
                result=response.status,response.read()
                conn.close()
                return result
            try:
                with patch.object(app,'ADDRESS',address):
                    for path in ['/','/app.js','/style.css','/orb.js','/api/state']:
                        self.assertEqual(request(path)[0],200)
                    self.assertEqual(request('/api/state',origin='https://invalid.example')[0],403)
                    self.assertEqual(request('/app.py')[0],404)
                    status,body=request('/api',{'action':'chat','text':'Note: Start here'})
                    self.assertEqual(status,200)
                    self.assertEqual(json.loads(body)['items'][0]['body'],'Start here')
            finally:
                server.shutdown()

if __name__ == '__main__':
    unittest.main()
