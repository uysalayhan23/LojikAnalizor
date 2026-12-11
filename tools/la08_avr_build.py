"""Build original LA04 for 16 MHz ATmega328P only. No upload or device access."""
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

BASE="7e15eb60a86522b603fefb97e84068b9f3b77c16"
BLOB="2ea19f2513d988f49fd19c5382c282103f7c7e6d"
FQBN="arduino:avr:pro:cpu=16MHzatmega328"
repo=Path(__file__).resolve().parents[1]
out=Path(os.environ["RUNNER_TEMP"])/"la08-avr"
out.mkdir(parents=True,exist_ok=True)
src=out/"source"/"LA04";src.mkdir(parents=True,exist_ok=True)
def call(args):
    p=subprocess.run([str(x) for x in args],cwd=repo,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=False)
    if p.returncode:
        print(p.stdout.decode("utf-8",errors="replace"),flush=True)
        raise RuntimeError(f"Command failed {p.returncode}: {args}")
    return p.stdout
data=call(["git","show",BASE+":firmware/LA04/LA04.ino"])
assert len(data)==4420 and hashlib.sha1(b"blob 4420\0"+data).hexdigest()==BLOB
(src/"LA04.ino").write_bytes(data)
assert (repo/"firmware/LA04/LA04.ino").read_bytes()==data
(out/"arduino-cli-version.txt").write_bytes(call(["arduino-cli","version"]))
(out/"core-list.txt").write_bytes(call(["arduino-cli","core","list"]))
(out/"board-details.txt").write_bytes(call(["arduino-cli","board","details","-b",FQBN]))
build=out/"build";binary=out/"binary";binary.mkdir()
log=call(["arduino-cli","compile","--fqbn",FQBN,"--warnings","all","--build-path",build,"--output-dir",binary,src])
(out/"compile.log").write_bytes(log);print(log.decode(errors="replace"))
hexfile=binary/"LA04.ino.hex";elf=binary/"LA04.ino.elf"
assert hexfile.is_file() and elf.is_file()
toolroot=Path.home()/".arduino15/packages/arduino/tools/avr-gcc"
tools=list(toolroot.glob("*/bin/avr-size"));assert len(tools)==1,tools
binpath=tools[0].parent
(out/"avr-gcc-version.txt").write_bytes(call([binpath/"avr-g++","--version"]))
sizes=call([binpath/"avr-size","-A",elf]);(out/"sections.txt").write_bytes(sizes)
sections={}
for line in sizes.decode().splitlines():
    m=re.match(r"^\s*(\.\S+)\s+(\d+)\s+\d+\s*$",line)
    if m:sections[m.group(1)]=int(m.group(2))
assert ".text" in sections and ".bss" in sections and ".data" in sections
flash=sections[".text"]+sections[".data"]
ram=sections[".data"]+sections[".bss"]+sections.get(".noinit",0)
assert 0<flash<=30720 and 0<ram<2048
elfbytes=elf.read_bytes();assert elfbytes[:4]==b"\x7fELF" and elfbytes[4:6]==b"\x01\x01" and int.from_bytes(elfbytes[18:20],"little")==83
symbols=call([binpath/"avr-nm","-S","--size-sort",elf]);(out/"symbols.txt").write_bytes(symbols)
assert re.search(rb"\b[Tt]\s+__vector_11\b",symbols)
(out/"disassembly.txt").write_bytes(call([binpath/"avr-objdump","-d","-S",elf]))
def decode_hex(path):
    image={};offset=0;eof=False;records=0
    for line in path.read_text(encoding="ascii").splitlines():
        assert line.startswith(":") and not eof
        raw=bytes.fromhex(line[1:]);assert len(raw)==raw[0]+5 and sum(raw)%256==0
        count,addr,kind=raw[0],int.from_bytes(raw[1:3],"big"),raw[3]
        payload=raw[4:-1];records+=1
        if kind==0:
            for i,b in enumerate(payload):
                a=offset+addr+i
                assert 0<=a<30720 and a not in image
                image[a]=b
        elif kind==1:
            assert count==0 and addr==0;eof=True
        elif kind in (2,4):
            assert count==2 and addr==0
            offset=int.from_bytes(payload,"big")<<(4 if kind==2 else 16)
        elif kind in (3,5):
            assert count==4 and addr==0
        else:raise ValueError(f"Unexpected record type {kind}")
    assert eof and image and min(image)==0
    return image,records
image,records=decode_hex(hexfile)
# Independent ELF->HEX extraction using the actual AVR binutils.
other=out/"elf-reconstructed.hex"
call([binpath/"avr-objcopy","-O","ihex","-R",".eeprom",elf,other])
assert decode_hex(other)[0]==image
assert len(image)==flash,(len(image),flash)
shutil.copy2(hexfile,out/"LA04-ATmega328P-16MHz.hex")
shutil.copy2(elf,out/"LA04-ATmega328P-16MHz.elf")
result={"status":"PASS","source_commit":BASE,"source_blob":BLOB,"source_bytes":len(data),"source_sha256":hashlib.sha256(data).hexdigest(),"fqbn":FQBN,"f_cpu_hz":16000000,"nominal_period_us":100,"flash_bytes":flash,"flash_limit":30720,"static_ram_bytes":ram,"ram_limit":2048,"ram_remaining_before_stack":2048-ram,"hex_records":records,"hex_data_bytes":len(image),"hex_max_address":max(image),"hex_sha256":hashlib.sha256(hexfile.read_bytes()).hexdigest(),"elf_sha256":hashlib.sha256(elfbytes).hexdigest(),"elf_machine":83,"timer1_compa_symbol":True,"elf_hex_equal":True,"8MHz":"UNSUPPORTED_ORIGINAL_SOURCE_GUARD","physical_upload":"NOT_RUN","physical_timing":"NOT_RUN","physical_com":"NOT_RUN","hardware_safety":"OPEN"}
(out/"acceptance.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
(out/"OKU.txt").write_text("LA04 ATmega328P 16 MHz build candidate. Only the application HEX (no bootloader). 8 MHz unsupported. Actual device programming, physical timing, COM and electrical acceptance NOT_RUN. No manufacturing or energization approval.\n",encoding="utf-8")
# Publish only useful artifacts, not temporary build cache or bootloader hex.
shutil.rmtree(build);shutil.rmtree(binary)
files=sorted(p for p in out.rglob("*") if p.is_file())
(out/"SHA256SUMS.txt").write_text("".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.relative_to(out).as_posix()+"\n" for p in files),encoding="utf-8")
print(json.dumps(result,indent=2),flush=True)
