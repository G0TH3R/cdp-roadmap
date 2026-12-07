// Exercise the exact adapter and boot code shipped in the ZIP; SplunkJS transport is mocked.
const vm=require('node:vm'), cp=require('node:child_process'), assert=require('node:assert/strict');
const j=cp.execFileSync('unzip',['-p','program-schedule-portable.zip','appserver/static/program-schedule-portable-1.js'],{encoding:'utf8'}); new vm.Script(j);
const adapter=j.indexOf('/* Read-only SplunkJS CSV adapter'), prefix=j.indexOf('\n}',j.indexOf('function scheduleAppId()'))+2;assert(adapter>prefix && prefix>0);
for(const [path,app] of [['/en-US/app/friend_ops/program_schedule','friend_ops'],['/proxy/fr-FR/app/planning-lab/program_schedule','planning-lab'],['/en-US/app/%2fother/program_schedule',null]]){
 let mount,opts;const host={};class Manager{constructor(o){opts=o;throw Error('mock transport stops after capturing dispatched search');}}
 const ctx={window:{location:{pathname:path},addEventListener(){}},document:{getElementById(){return host}},setTimeout,clearTimeout,CDPSchedule:{mount(h,v){mount=v}},require(deps,cb){cb(Manager,{make_url:p=>p},{})}};
 vm.runInNewContext(j.slice(0,prefix)+'\n'+j.slice(adapter),ctx);if(!app){assert(!mount);continue;}assert.equal(new URL(mount.editorUrl,'https://example.invalid').searchParams.get('namespace'),app);assert.equal(new URL(mount.editorUrl,'https://example.invalid').searchParams.get('lookup'),'program_schedule.csv');mount.loadData().catch(()=>{});assert.equal(opts.app,app);assert(opts.search.startsWith('| inputlookup max=1001 program_schedule.csv\n'));assert(!opts.search.includes('cdp_roadmap'));}
console.log('PASS: packaged JS syntax; two destination app namespaces; bounded CSV dispatch; matching editor targets; invalid route rejected.');
