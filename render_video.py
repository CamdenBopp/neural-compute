"""Render a moving pattern with the same sine weights used for audio/images."""

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np

from primitives import load_model, oscillate, write_image


def main():
    root = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkpoint', type=Path, default=root / 'artifacts/compute.safetensors')
    parser.add_argument('--profile', choices=['mlp', 'structured'], default='mlp')
    parser.add_argument('--output', type=Path, default=root / 'artifacts/moving-pattern.mp4')
    args = parser.parse_args()
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        parser.error('Video encoding requires ffmpeg and ffprobe on PATH')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.profile == 'structured':
        from precision import load_operator
        if args.checkpoint.name != 'compute.safetensors':
            parser.error('Structured checkpoints must be the profile directory\'s compute.safetensors')
        model = load_operator(args.checkpoint.parent, 'compute')
    else:
        model = load_model(args.checkpoint)
    weights_hash = hashlib.sha256(args.checkpoint.read_bytes()).hexdigest()
    size, fps, frames = 256, 24, 48
    xx, yy = np.meshgrid(np.linspace(0, 8, size), np.linspace(0, 8, size))
    temporary = args.output.with_name(args.output.stem + '.partial.mp4')
    command = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo',
               '-pixel_format', 'gray', '-video_size', f'{size}x{size}', '-framerate', str(fps),
               '-i', '-', '-an', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18',
               '-movflags', '+faststart', str(temporary)]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stderr=subprocess.PIPE) as process:
        for frame in range(frames):
            values = oscillate(model, xx + yy - frame / fps)
            if frame == 0:
                write_image(args.output.with_suffix('.preview.png'), values)
            pixels = (np.clip((values + 1) / 2, 0, 1) * 255).astype(np.uint8)
            process.stdin.write(pixels.tobytes())
        process.stdin.close()
        error = process.stderr.read().decode()
        if process.wait() != 0:
            raise RuntimeError(f'Video encoding failed: {error}')
    probe = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0',
                            '-show_entries', 'stream=width,height,avg_frame_rate,nb_read_frames,codec_name,duration',
                            '-of', 'json', str(temporary)], check=True, capture_output=True, text=True)
    stream = json.loads(probe.stdout)['streams'][0]
    if (stream['width'], stream['height'], int(stream['nb_read_frames'])) != (size, size, frames):
        raise RuntimeError('Encoded video dimensions/frame count differ from request')
    checksums = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(temporary), '-f', 'framemd5', '-'],
                              check=True, capture_output=True, text=True).stdout
    frame_hashes = [line.rsplit(',', 1)[1].strip() for line in checksums.splitlines() if line and not line.startswith('#')]
    if len(frame_hashes) != frames or len(set(frame_hashes)) < 2:
        raise RuntimeError('Decoded video is missing frames or motion')
    temporary.replace(args.output)
    if weights_hash != hashlib.sha256(args.checkpoint.read_bytes()).hexdigest():
        raise RuntimeError('Rendering changed model weights')
    metadata = {'checkpoint': str(args.checkpoint), 'checkpoint_sha256': weights_hash, 'operator_profile': args.profile,
                'video_sha256': hashlib.sha256(args.output.read_bytes()).hexdigest(),
                'stream': stream, 'unique_decoded_frames': len(set(frame_hashes)),
                'limits': 'Python supplies spatial/time coordinates and phase wrapping; the trained scalar network supplies frame values. FFmpeg encodes/decodes the resulting pixels. This is shared-weight numerical reuse, not learned motion planning or video understanding.'}
    args.output.with_suffix('.json').write_text(json.dumps(metadata, indent=2) + '\n')
    print(json.dumps(metadata, indent=2))


if __name__ == '__main__':
    main()
