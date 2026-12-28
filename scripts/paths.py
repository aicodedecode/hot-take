import os,json
HERE=os.path.dirname(os.path.abspath(__file__));SKILL=os.path.dirname(HERE)
WORK=os.path.abspath(os.environ.get('WORK',SKILL+'/work'));os.makedirs(WORK,exist_ok=True)
CFG=json.load(open(os.environ.get('CONFIG',SKILL+'/config.json'),encoding='utf8'))
