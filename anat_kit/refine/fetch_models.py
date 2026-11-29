"""Download the refine models and record each repository's declared licence."""
import json
from huggingface_hub import model_info, snapshot_download
REPOS = {
 'stabilityai/stable-diffusion-xl-base-1.0': ['model_index.json', 'scheduler/*', 'tokenizer*/*', 'text_encoder*/config.json', 'text_encoder*/model.fp16.safetensors',
                                              'unet/config.json', 'unet/diffusion_pytorch_model.fp16.safetensors', 'LICENSE.md'],
 'madebyollin/sdxl-vae-fp16-fix': ['config.json', 'diffusion_pytorch_model.safetensors'],
 'diffusers/controlnet-depth-sdxl-1.0-small': ['config.json', 'diffusion_pytorch_model.fp16.safetensors'],
 'diffusers/controlnet-canny-sdxl-1.0-small': ['config.json', 'diffusion_pytorch_model.fp16.safetensors'],
 'depth-anything/Depth-Anything-V2-Small-hf': None,
 'facebook/dinov2-small': None,
}
out = {}
for repo, allow in REPOS.items():
    info = model_info(repo)
    out[repo] = dict(licence=(info.card_data or {}).get('license'), sha=info.sha, gated=info.gated)
    print(repo, out[repo], flush=True)
    snapshot_download(repo, allow_patterns=allow)
json.dump(out, open('model_licences.json', 'w'), indent=1)
print('DONE')
