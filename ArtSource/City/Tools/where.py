"""Where things are. Pictures to look at and other throwaway files go to OUT, not into the repo."""
import os,sys,tempfile
HERE=os.path.dirname(os.path.abspath(__file__)); CITY=os.path.dirname(HERE); ROOT=os.path.dirname(os.path.dirname(CITY)); TILES=os.path.join(CITY,'Tiles')+'/'; MESHES=os.path.join(CITY,'Meshes')+'/'; ENV=os.path.join(ROOT,'ArtSource','Env')+'/'
OUT=os.environ.get('CITY_CHECK') or os.path.join(tempfile.gettempdir(),'city_check'); OUT+='/'; os.makedirs(OUT,exist_ok=True); sys.path[:0]=[HERE,os.path.join(ROOT,'Scripts')]
