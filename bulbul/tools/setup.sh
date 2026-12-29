#!/bin/bash
# Installs the voice engine in $1 (an empty folder outside the repository). About 3 minutes.
set -e
D=$(realpath -m "$1"); T=$(cd "$(dirname "$0")" && pwd); mkdir -p "$D/voices"; cd "$D"
command -v ffmpeg >/dev/null || (apt-get update -qq && apt-get install -y -qq ffmpeg)
[ -x tts/bin/python ] || uv venv -q -p 3.12 tts
uv pip install -q -p tts/bin/python -r "$T/requirements.txt" zstandard
H=https://huggingface.co/hexgrad/Kokoro-82M/resolve/main
for f in config.json kokoro-v1_0.pth voices/af_heart.pt voices/af_bella.pt voices/am_michael.pt voices/bf_emma.pt voices/bm_george.pt; do
  [ -s "$f" ] || curl -sfL --retry 4 --retry-all-errors --retry-delay 8 -o "$f" "$H/$f"
done
# spaCy's small English model, from conda-forge (GitHub releases may be blocked)
if ! tts/bin/python -c 'import importlib.util as u,sys;sys.exit(u.find_spec("en_core_web_sm") is None)'; then
  N=spacy-model-en_core_web_sm-3.8.0-pyhd8ed1ab_0; mkdir -p spacy
  curl -sfL --retry 4 -o spacy/m.conda "https://conda.anaconda.org/conda-forge/noarch/$N.conda"
  tts/bin/python -I - <<'P'
import zipfile,zstandard,tarfile,io,shutil,os,sysconfig
z=zipfile.ZipFile('spacy/m.conda');n=[x for x in z.namelist() if x.startswith('pkg-')][0]
tarfile.open(fileobj=io.BytesIO(zstandard.ZstdDecompressor().stream_reader(z.read(n)).read())).extractall('spacy/p',filter='data')
for d in os.listdir('spacy/p/site-packages'):shutil.copytree('spacy/p/site-packages/'+d,sysconfig.get_paths()['purelib']+'/'+d,dirs_exist_ok=True)
P
fi
echo READY
