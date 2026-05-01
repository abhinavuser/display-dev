import os

bin_file = 'data/video.bin'
h_file = 'video_data.h'

if not os.path.exists(bin_file):
    print("video.bin not found!")
    exit(1)

with open(bin_file, 'rb') as f:
    data = f.read()

with open(h_file, 'w') as f:
    f.write('// Auto-generated video data\n')
    f.write('#include <pgmspace.h>\n\n')
    f.write(f'const uint32_t video_data_len = {len(data)};\n')
    f.write('const uint8_t video_data[] PROGMEM = {\n')
    
    for i, byte in enumerate(data):
        if i % 16 == 0:
            f.write('    ')
        f.write(f'0x{byte:02x}, ')
        if (i + 1) % 16 == 0:
            f.write('\n')
            
    f.write('\n};\n')

print(f"Successfully converted {bin_file} to {h_file}")
