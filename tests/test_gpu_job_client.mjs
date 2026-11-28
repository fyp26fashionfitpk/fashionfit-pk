import test from 'node:test'
import assert from 'node:assert/strict'
import {runGpuJob} from '../src/frontend/src/lib/gpuJobClient.js'
const response=(status,data)=>({status,ok:status<400,json:async()=>data})
test('busy receipt polling uses same job until complete',async()=>{
 const requests=[];const replies=[response(429,{}),response(202,{job_id:'abc',status:'queued'}),response(200,{job_id:'abc',status:'running'}),response(200,{job_id:'abc',status:'completed',result:{result_image:'image'}})]
 const result=await runGpuJob({submitUrl:'https://worker/jobs/vton',sleep:async()=>{},fetcher:async(url,options)=>{requests.push([url,options.method]);return replies.shift()}})
 assert.equal(result.result_image,'image');assert.deepEqual(requests.map(x=>x[1]),['POST','POST','GET','GET']);assert.equal(requests[2][0],'https://worker/jobs/abc')
})
test('lost submission retries and recovers receipt',async()=>{
 let count=0
 const result=await runGpuJob({submitUrl:'/jobs/vton',sleep:async()=>{},fetcher:async()=>{if(count++===0)throw Error('lost');return count===2?response(202,{job_id:'same'}):response(200,{status:'completed',result:{ok:true}})}})
 assert.equal(result.ok,true)
})
test('failed job surfaces worker message',async()=>{
 await assert.rejects(runGpuJob({submitUrl:'/jobs/vton',sleep:async()=>{},fetcher:async()=>response(200,{job_id:'failed',status:'failed',error:{message:'GPU failed'}})}),/GPU failed/)
})
test('aborted caller submits nothing',async()=>{
 const controller=new AbortController();controller.abort()
 await assert.rejects(runGpuJob({submitUrl:'/jobs/vton',signal:controller.signal,fetcher:()=>{throw Error('must not run')}}),{name:'AbortError'})
})
