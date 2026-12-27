"""Cut a finished H.264 film into self-contained pieces of about ten seconds for the web page (each one a small MP4 that also continues the one before).
  split.py film.mp4 folder [seconds]      writes folder/000.mp4 ... and folder/index.json (codecs, length, start and size of every piece)"""
import sys, os, json, struct, subprocess, glob
def boxes(b, a, z):
    while a+8 <= z:
        n, t = struct.unpack(">I4s", b[a:a+8]); h = 8
        if n == 1: n = struct.unpack(">Q", b[a+8:a+16])[0]; h = 16
        yield t.decode("latin1"), a, a+h, a+n; a += n
def find(b, a, z, *path):
    for t, _, i, e in boxes(b, a, z):
        if t == path[0]: yield from (((i, e),) if len(path) == 1 else find(b, i, e, *path[1:]))
def main(src, out, step=10.):
    os.makedirs(out, exist_ok=True); [os.remove(p) for p in glob.glob(out+"/*.mp4")]; tmp = out+"/all.tmp"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-map", "0:a:0", "-c", "copy", "-map_metadata", "-1", "-map_chapters", "-1", "-movflags", "frag_keyframe+empty_moov+default_base_moof+negative_cts_offsets", "-f", "mp4", tmp], check=True)
    b = open(tmp, "rb").read(); top = list(boxes(b, 0, len(b))); init = b"".join(b[a:e] for t, a, _, e in top if t in ("ftyp", "moov")); moov = next((i, e) for t, _, i, e in top if t == "moov"); scale = {}; codec = {}
    for i, e in find(b, *moov, "trak"):
        h = next(find(b, i, e, "tkhd"))[0]; tid = struct.unpack(">I", b[h+(12 if b[h] == 0 else 20):][:4])[0]; m = next(find(b, i, e, "mdia", "mdhd"))[0]; scale[tid] = struct.unpack(">I", b[m+(12 if b[m] == 0 else 20):][:4])[0]
        s = next(find(b, i, e, "mdia", "minf", "stbl", "stsd"))[0]+8; k = b[s+4:s+8]
        if k == b"avc1": c = b.index(b"avcC", s); codec["v"] = "avc1."+b[c+5:c+8].hex(); video = tid
        elif k == b"mp4a": codec["a"] = "mp4a.40.2"
    parts = []; cur = None
    for j, (t, a, i, e) in enumerate(top):
        if t != "moof": continue
        st = None
        for x, y in find(b, i, e, "traf"):
            h = next(find(b, x, y, "tfhd"))[0]; tid = struct.unpack(">I", b[h+4:h+8])[0]; d = next(find(b, x, y, "tfdt"))[0]
            if tid == video: st = (struct.unpack(">Q", b[d+4:d+12])[0] if b[d] else struct.unpack(">I", b[d+4:d+8])[0])/scale[tid]
        assert top[j+1][0] == "mdat"
        if st is not None and (cur is None or st >= (len(parts))*step-.02): cur = [st, []]; parts.append(cur)      # a piece starts at the first key frame on or after its ten-second mark
        cur[1].append((a, top[j+1][3]))
    size = []
    for k, (st, m) in enumerate(parts):
        p = init+b"".join(b[x:y] for x, y in m); size.append(len(p)); open(f"{out}/{k:03d}.mp4", "wb").write(p)
    os.remove(tmp); d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout)
    json.dump(dict(mime=f'video/mp4; codecs="{codec["v"]}, {codec["a"]}"', length=round(d, 3), start=[round(p[0], 3) for p in parts], size=size), open(out+"/index.json", "w")); print(len(parts), "pieces,", round(sum(size)/1e6, 1), "MB, largest", round(max(size)/2**20, 1), "MiB;", codec, "length", d)
if __name__ == "__main__": main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 10.)
