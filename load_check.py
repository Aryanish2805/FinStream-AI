"""Bounded local HTTP benchmark against real scoring. Never targets a remote host."""
import asyncio,time,httpx
async def run():
    timings=[]
    async with httpx.AsyncClient(base_url='http://127.0.0.1:8765',trust_env=False,timeout=20) as client:
        async def user():
            for i in range(15):
                start=time.perf_counter()
                if i%3:
                    r=await client.post('/api/score',json={'kind':'TRANSFER','cents':100000+i})
                    assert 0<=r.raise_for_status().json()['score']<=1
                else:
                    r=await client.get('/api/overview')
                    assert r.raise_for_status().json()['worker']
                timings.append((time.perf_counter()-start)*1000)
        await asyncio.gather(*(user() for _ in range(8)))
    print(len(timings),'successful requests, 8 clients, p95 %.1f ms'%sorted(timings)[113])
if __name__=='__main__':
    asyncio.run(run())
