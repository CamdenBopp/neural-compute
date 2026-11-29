"""Prepare a second arm that contracts poles only when the original check fails."""
from pathlib import Path
import shutil

out=Path(__file__).resolve().parent
dest=out/"stabilized"
dest.mkdir(exist_ok=True)
shutil.copyfile(out/"executable/render.c.in",dest/"render.c.in")
original=(out/"executable/run.py").read_text()
target="        local.append(beta)"
assert original.count(target)==1
change="""        radius=float(np.max(abs(np.roots(np.r_[1.,-beta]))))
        if radius>=1:
            # Scaling lag k by factor**k scales every pole by factor.
            beta=beta*(0.999/radius)**np.arange(1,len(beta)+1)
        local.append(beta)"""
(dest/"run.py").write_text(original.replace(target,change))
