const crypto=require('crypto'),fs=require('fs');
const {promisify}=require('util');
const exec=promisify(require('child_process').execFile);
const api='https://graph.facebook.com/v25.0/';
const owner='kartyxx-pixel/herzensfaeden-media', file='token.enc.json';
const app='2168721147082903', uid='17841438750247333';
const key=crypto.scryptSync(process.env.META_APP_SECRET,'herzensfaeden-token-v1',32);
function decode(s){const o=JSON.parse(s);const d=crypto.createDecipheriv('aes-256-gcm',key,Buffer.from(o.iv,'base64'));d.setAuthTag(Buffer.from(o.tag,'base64'));return Buffer.concat([d.update(Buffer.from(o.data,'base64')),d.final()]).toString('utf8')}
function encode(s){const iv=crypto.randomBytes(12),c=crypto.createCipheriv('aes-256-gcm',key,iv);const data=Buffer.concat([c.update(s,'utf8'),c.final()]);return JSON.stringify({iv:iv.toString('base64'),tag:c.getAuthTag().toString('base64'),data:data.toString('base64')})}
async function request(url,options={}){const r=await fetch(url,{redirect:'error',...options});if(!r.ok)throw Error('HTTP '+r.status);return r.json()}
async function verify(token){const r=await request(api+uid+'?fields=id,username',{headers:{Authorization:'Bearer '+token}});if(r.id!==uid||r.username.toLowerCase()!=='kartyx.de')throw Error('Wrong Instagram account')}
(async()=>{
const action=process.argv[2];if(!['renew','load'].includes(action))throw Error('Invalid action');
const token=fs.existsSync(file)?decode(fs.readFileSync(file,'utf8')):process.env.IG_ACCESS_TOKEN;
if(!token)throw Error('Missing token');await verify(token);
if(action==='load'){
 const output=process.env.RUNNER_TEMP+'/instagram-token';
 fs.writeFileSync(output,token,{mode:0o600});console.log('Verified token for @kartyx.de');return;
}
const params=new URLSearchParams({grant_type:'fb_exchange_token',client_id:app,client_secret:process.env.META_APP_SECRET,set_token_expires_in_60_days:'true',fb_exchange_token:token});
const renewed=await request(api+'oauth/access_token?'+params);if(!renewed.access_token)throw Error('Meta did not return token');
await verify(renewed.access_token);
fs.writeFileSync(file,encode(renewed.access_token),{mode:0o600});
const {stdout}=await exec('git',['hash-object',file]);console.log('Encrypted token prepared, blob '+stdout.trim());
})().catch(e=>{console.error('Token operation failed:',e.message.replace(/https?:.*/,'request error'));process.exitCode=1});
