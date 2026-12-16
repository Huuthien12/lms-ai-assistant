import os,sys,pathlib,subprocess,shutil
ROOT=pathlib.Path(r'D:\DeepTuTor-verified').resolve()
TEST=pathlib.Path(r'D:\DeepTuTor-verified\tmp\ui-backend-test-20261205').resolve()
def check(path):
    if isinstance(path,(str,bytes,os.PathLike)):
        value=os.fsdecode(path)
        if value.lower()=='nul': return
        resolved=pathlib.Path(value).resolve()
        if not resolved.is_relative_to(TEST): raise PermissionError('test filesystem write outside isolated runtime denied')
def guard(event,args):
    if event=='open' and len(args)>=3:
        mode,flags=args[1],args[2]
        if (isinstance(mode,str) and any(c in mode for c in 'wax+')) or (isinstance(flags,int) and flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)): check(args[0])
    elif event in ('os.mkdir','os.remove','os.rmdir','os.chmod','os.utime') and args: check(args[0])
    elif event in ('os.rename','os.replace') and len(args)>=2: check(args[0]); check(args[1])
sys.addaudithook(guard)
os.environ['PYTHONDONTWRITEBYTECODE']='1'
os.environ['PYTHON_DOTENV_DISABLED']='1'
os.environ['LMS_DB_SERVER']='localhost'
os.environ['LMS_DB_NAME']='LMS_DeepTutor_UI_Test'
os.environ['LMS_DB_DRIVER']='ODBC Driver 17 for SQL Server'
os.environ['LMS_UPLOAD_DIR']=str(TEST/'uploads')
os.environ['DEEPTUTOR_DIR']=str(ROOT/'DeepTutor')
os.environ['DEEPTUTOR_EXE']=str(ROOT/'DeepTutor'/'.venv'/'Scripts'/'deeptutor.exe')
os.environ['DEEPTUTOR_RUNTIME_DIR']=str(TEST/'runtime')
os.environ['DEEPTUTOR_HOME']=str(TEST/'retrieval')
os.environ['DEEPTUTOR_OWN_CAPABILITY_ENABLED']='true'
os.environ['MOODLE_BASE_URL']='http://127.0.0.1:8088'
os.environ['OLLAMA_BASE_URL']='http://127.0.0.1:11434'
os.environ['OLLAMA_MODEL']='qwen2.5:3b'
os.environ['OLLAMA_TIMEOUT_SECONDS']='120'
os.environ['DEMO_DPAPI_SECRET_DIR']=str(pathlib.Path(os.environ['LOCALAPPDATA'])/'DeepTutor'/'demo-accounts')
os.environ['DEMO_QUICK_LOGIN_ENABLED']='true'
os.environ['PYTHONPATH']=str(ROOT/'DeepTutor')+os.pathsep+str(ROOT)
for key in ('MOODLE_TOKEN','LMS_MOODLE_DISCOVERY_TOKEN','MOODLE_CAPABILITY_SERVICE_TOKEN','GROQ_API_KEY','OPENAI_API_KEY'):
    os.environ.pop(key,None)
# Read only the dedicated DPAPI-protected local-test capability credential.
secret_path=ROOT/'experiments'/'document_intelligence'/'secrets'/'moodle-capability.dpapi'
helper=ROOT/'lms-dlu-demo'/'demo_dpapi_secret_loader.ps1'
powershell=r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
if secret_path.is_file() and helper.is_file() and pathlib.Path(powershell).is_file():
    try:
        env=os.environ.copy()
        system_root=env.get('SystemRoot') or env.get('SYSTEMROOT')
        program_files=env.get('ProgramFiles') or env.get('PROGRAMFILES')
        if system_root and program_files:
            env['PSModulePath']=os.pathsep.join((str(pathlib.Path(program_files)/'WindowsPowerShell'/'Modules'),str(pathlib.Path(system_root)/'System32'/'WindowsPowerShell'/'v1.0'/'Modules')))
        result=subprocess.run([powershell,'-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(helper),'-SecretPath',str(secret_path)],capture_output=True,text=True,timeout=5,check=False,env=env)
        token=result.stdout.strip() if result.returncode==0 else ''
        if token and not any(c.isspace() for c in token): os.environ['MOODLE_CAPABILITY_SERVICE_TOKEN']=token
    except (OSError,subprocess.SubprocessError):
        pass
for path in (TEST/'uploads',TEST/'runtime',TEST/'retrieval'):
    if not path.resolve().is_relative_to(TEST): raise RuntimeError('test path isolation failed')
    path.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'lms-dlu-demo'));sys.path.insert(1,str(ROOT))
import main
assert pathlib.Path(main.__file__).resolve()==ROOT/'lms-dlu-demo'/'main.py'
assert main.SERVER.lower()=='localhost' and main.DATABASE=='LMS_DeepTutor_UI_Test'
assert main.UPLOAD_DIR==str(TEST/'uploads')
assert main.DEEPTUTOR_CONFIG.deeptutor_dir==ROOT/'DeepTutor'
assert main.DEEPTUTOR_CONFIG.runtime_dir==TEST/'runtime'
assert main.DEEPTUTOR_CONFIG.python_executable.is_file()
with main.get_connection() as conn:
    row=conn.cursor().execute("SELECT DB_NAME(), CAST(SERVERPROPERTY('InstanceName') AS nvarchar(128))").fetchone()
    if row[0]!='LMS_DeepTutor_UI_Test' or row[1] is not None: raise RuntimeError('SQL test identity check failed')
print('ISOLATION PREFLIGHT PASS: source=root; DB=LMS_DeepTutor_UI_Test; runtime/upload/retrieval=test-only',flush=True)
import uvicorn
uvicorn.run(main.app,host='127.0.0.1',port=8002,log_level='info',access_log=False)
