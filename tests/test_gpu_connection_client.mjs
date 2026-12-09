import test from 'node:test'
import assert from 'node:assert/strict'
import {probeGpuWorker} from '../src/frontend/src/lib/gpuConnectionClient.js'
test('connection verifies token and exposes busy state without pretending unauthenticated readiness', async()=>{
 const calls=[]
 const fetcher=async(url,opts)=>{calls.push([url,opts]);return url.endsWith('/health')?{ok:true,json:async()=>({auth_required:true,queue_accepting:false})}:{ok:false,status:401}}
 const r=await probeGpuWorker('https://worker.example/','wrong',{fetcher})
 assert.equal(r.authenticated,false);assert.equal(r.data.queue_accepting,false);assert.match(r.authError,/401/)
 assert.equal(calls[1][1].headers.Authorization,'Bearer wrong');assert.equal(calls[1][1].redirect,'error')
})
test('connection deadline aborts an unresponsive endpoint',async()=>{
 const fetcher=(_,opts)=>new Promise((resolve,reject)=>opts.signal.addEventListener('abort',()=>reject(new Error('aborted')),{once:true}))
 await assert.rejects(probeGpuWorker('https://worker.example','secret',{fetcher,timeoutMs:5}),/aborted/)
})
test('invalid base URLs never receive a token',async()=>{
 let calls=0;const fetcher=async()=>{calls++}
 for(const url of ['http://remote.example','https://name:secret@worker.example','https://worker.example/health','https://worker.example/?token=value'])await assert.rejects(probeGpuWorker(url,'secret',{fetcher}))
 assert.equal(calls,0)
})
