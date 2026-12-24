"""Read-only public API smoke test or Docker integration readiness check."""
import sys,time,httpx

def check(base,stack=False):
    with httpx.Client(base_url=base,timeout=20) as client:
        def get(path):
            return client.get('/api/'+path).raise_for_status().json()
        if not stack:
            health=get('health')
            assert health['store']=='available'
        data=get('overview')
        assert data['worker'] and data['rows']
        assert data['source']=='Kafka', data['source']
        if stack:
            assert get('minutes')['minutes']
            assert get('warehouse')['customers']
        else:
            assert data['model']['version']==health['model']
            assert len(data['rows'])==600
            assert client.get('/api/reviews').status_code==401
        time.sleep(5)
        nxt=get('overview')
        assert nxt['source']=='Kafka', nxt['source']
        assert nxt['rows'][0]['seq']>data['rows'][0]['seq']
        assert abs(time.time()-nxt['last'])<60
        print('Healthy',data['source'],data['model']['version'])

if __name__=='__main__':
    if '--stack' in sys.argv:
        for i in range(60):
            try:
                check('http://127.0.0.1:8000',True)
                break
            except (httpx.HTTPError,AssertionError,KeyError,IndexError):
                if i==59: raise
                time.sleep(5)
    else:
        check('https://finstream-aryanish.vercel.app')
