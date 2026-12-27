"""Load VoxCPM2 with its language models in 8-bit, converted one layer at a time to stay inside memory."""
import torch,gc,torch.nn as nn,warnings; warnings.filterwarnings("ignore")
import torch.ao.nn.quantized.dynamic as nnqd
from torch.ao.quantization import default_dynamic_qconfig
def q(m):
    for n,c in list(m.named_children()):
        if isinstance(c,nn.Linear) and c.in_features>=64:
            l=nn.Linear(c.in_features,c.out_features,bias=c.bias is not None); l.weight=nn.Parameter(c.weight.detach().float(),requires_grad=False)
            if c.bias is not None: l.bias=nn.Parameter(c.bias.detach().float(),requires_grad=False)
            l.qconfig=default_dynamic_qconfig; setattr(m,n,nnqd.Linear.from_float(l)); del l,c
        else: q(c)
def load(threads=4):
    torch.set_num_threads(threads); from voxcpm import VoxCPM
    m=VoxCPM.from_pretrained("openbmb/VoxCPM2",load_denoiser=False,optimize=False,device="cpu",local_files_only=True); t=m.tts_model
    for n in ("base_lm","residual_lm"): q(getattr(t,n)); gc.collect()
    t.float(); t.config.dtype="float32"
    for n in ("base_lm","residual_lm"): getattr(t,n).setup_cache(1,2048,t.device,torch.float32)
    gc.collect(); return m
