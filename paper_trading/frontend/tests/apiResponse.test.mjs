import test from 'node:test';
import assert from 'node:assert/strict';
import {ApiError,readApiResponse} from '../src/api.ts';

test('offline proxy empty response gives connection guidance, not a JSON stack error',async()=>{
 await assert.rejects(readApiResponse(new Response('',{status:502})),e=>e instanceof ApiError&&e.code==='BACKEND_UNAVAILABLE'&&e.status===502&&e.message.includes('FastAPI'));
});
test('malformed success never becomes a successful instruction or silent retry',async()=>{
 for(const body of ['broken','null','42'])await assert.rejects(readApiResponse(new Response(body)),e=>e instanceof ApiError&&['INVALID_RESPONSE','BACKEND_UNAVAILABLE'].includes(e.code));
});
test('structured rejection preserves exact re-quote semantics',async()=>{
 await assert.rejects(readApiResponse(new Response(JSON.stringify({error:{message:'Review changed price',code:'REQUOTE_REQUIRED'}}),{status:409})),e=>e instanceof ApiError&&e.code==='REQUOTE_REQUIRED'&&e.status===409);
});
test('valid object and array responses are unchanged',async()=>{
 for(const value of [{cash_paise:100},[{symbol:'WIPRO'}]])assert.deepEqual(await readApiResponse(new Response(JSON.stringify(value))),value);
});
