# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["mcp==1.30.0"]
# ///
"""Local, project-scoped Blender assembly tools over stdio."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Annotated
from mcp.server.fastmcp import FastMCP, Image
from pydantic import BaseModel, ConfigDict, Field

app = FastMCP("Blender assembly")
root = Path(sys.argv[1]).resolve(strict=True)
blender = Path(sys.argv[2]).resolve(strict=True)
source = root / "ArtSource"
output = root / "Saved" / "BlenderAssembly"
formats = {".glb", ".fbx", ".bvh"}
Number = Annotated[float, Field(allow_inf_nan=False, ge=-100000, le=100000)]
Vector = tuple[Number, Number, Number]

class Part(BaseModel):
    model_config = ConfigDict(extra="forbid")
    file: str = Field(description="Path relative to ArtSource")
    position: Vector = (0,0,0)
    rotation: Vector = (0,0,0)
    scale: float = Field(default=1,gt=0,le=1000,allow_inf_nan=False)
    parent: int | None = Field(default=None,ge=0,description="Zero-based earlier part index")
    bone: str | None = Field(default=None,max_length=128)

def checked(path):
    item=(source/path).resolve(strict=True)
    if not item.is_relative_to(source.resolve()) or not item.is_relative_to(root) or not item.is_file() or item.suffix.lower() not in formats:
        raise ValueError("Choose a local GLB, FBX or BVH inside ArtSource")
    return item

@app.tool()
def find_parts(query: str, offset: int = 0) -> dict:
    """Find source models or animation clips by filename. Results are relative to ArtSource."""
    files=sorted(p.relative_to(source).as_posix() for p in source.rglob("*")
                 if p.suffix.lower() in formats and query.casefold() in p.name.casefold() and p.is_file())
    start=max(0,offset)
    return {"count":len(files),"files":files[start:start+100]}

@app.tool()
def assemble(parts: list[Part], frame: int = 1) -> dict:
    """Build a new blend and PNG. Metres, XYZ degrees. BVH uses centimetres. Attach props to imported bones by exact name. Does not retarget clips."""
    if not 1<=len(parts)<=32 or not 1<=frame<=10000:
        raise ValueError("Expected 1 to 32 parts and frame 1 to 10000")
    models=[]
    for i,part in enumerate(parts):
        if (part.parent is not None and part.parent>=i) or (part.bone and part.parent is None):
            raise ValueError("An attachment needs an earlier parent")
        models.append({**part.model_dump(),"file":str(checked(part.file))})
    if not output.resolve().is_relative_to(root):
        raise ValueError("Output must stay in the project")
    output.mkdir(exist_ok=True,parents=True)
    folder=Path(tempfile.mkdtemp(prefix="assembly-",dir=output))
    manifest=folder/"parts.json"
    manifest.write_text(json.dumps({"parts":models,"frame":frame}),encoding="utf-8")
    keep={"PATH","SYSTEMROOT","WINDIR","TEMP","TMP","USERPROFILE","APPDATA","LOCALAPPDATA","PROGRAMDATA","PROGRAMFILES","HOMEPATH","HOMEDRIVE","USERNAME","COMSPEC","SYSTEMDRIVE","NUMBER_OF_PROCESSORS","PROCESSOR_ARCHITECTURE","PUBLIC","PROGRAMFILES(X86)","PROGRAMW6432","ALLUSERSPROFILE"}
    env={k:v for k,v in os.environ.items() if k.upper() in keep}
    if os.name=="nt":
        env.setdefault("WINDIR",os.environ["SYSTEMROOT"])
        env.setdefault("TEMP",tempfile.gettempdir())
        env.setdefault("TMP",env["TEMP"])
        env.setdefault("USERPROFILE",str(Path.home()))
        env.setdefault("LOCALAPPDATA",str(Path.home()/"AppData"/"Local"))
        env.setdefault("APPDATA",str(Path.home()/"AppData"/"Roaming"))
    with (folder/"blender.log").open("w") as log:
        proc=subprocess.run([str(blender),"--background","--factory-startup","--disable-autoexec","--python-exit-code","1",
                             "--python",str(Path(__file__).with_name("worker.py")),"--",str(manifest)],
                            cwd=folder,env=env,
                            stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,timeout=300)
    if proc.returncode:
        raise RuntimeError(f"Blender failed. See {folder/'blender.log'}")
    return json.loads((folder/"result.json").read_text(encoding="utf-8"))

@app.tool()
def preview(assembly: str) -> Image:
    """Show the PNG from a previous assemble result using its assembly name."""
    p=(output/assembly/"preview.png").resolve(strict=True)
    if p.parent.parent!=output.resolve() or not p.is_relative_to(root) or p.name!="preview.png":
        raise ValueError("Unknown assembly")
    return Image(path=str(p))

if __name__=="__main__":
    app.run(transport="stdio")
