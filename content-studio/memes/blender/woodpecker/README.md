# Woodpecker Short (STS-70, 1995) in the Blender look

Free and local: `pip install bpy==5.2.6 numpy scipy scikit-image` (Python 3.13).

1. `python shots.py s1 fr 900 1600 8` for each scene s1 to s11 (existing pictures are skipped; about 10 s a picture on 4 cores)
2. `mix.py <film kit folder> <film python>` makes `mix.wav`
3. `python3 comp.py 4` adds the text and writes `out/%05d.jpg` (1080x1920, 24 fps)
4. Join with ffmpeg; bring the sound to -14 LUFS

The spoken wav files are not in the repo; the word times are in `voice/*.json`.

Facts: https://www.nasa.gov/mission/sts-70 , https://en.wikipedia.org/wiki/STS-70 ,
https://www.americaspace.com/2020/05/29/woodpecker-attack-remembering-sts-70-25-years-on/
