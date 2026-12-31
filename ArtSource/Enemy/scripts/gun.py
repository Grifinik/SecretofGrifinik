from posing import gun_at
if os.environ.get('ELITE'): sys.path.insert(0,'rifle_big'); from biglook import rifle
else: sys.path.insert(0,'rifle'); from rlook import rifle
rifle(gun_at(Rr))
