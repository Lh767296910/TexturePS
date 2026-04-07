import sys
import os
import struct
import numpy as np

def process_dds(input_path, margin_ratio=0.1, output_dir=None):
    base, ext = os.path.splitext(input_path)
    if ext.lower() != '.dds':
        print(f"错误: {input_path} 不是 DDS 文件。")
        return

    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        filename = os.path.basename(input_path)
        name, _ = os.path.splitext(filename)
        output_path = os.path.join(output_dir, f"{name}_seamless{ext}")
    else:
        output_path = f"{base}_seamless{ext}"

    try:
        with open(input_path, 'rb') as f:
            magic = f.read(4)
            if magic != b'DDS ':
                print(f"错误: {input_path} 不是有效的 DDS 文件。")
                return
            
            header = bytearray(f.read(124))
            
            # 从文件头解析高度和宽度
            height = struct.unpack('<I', header[8:12])[0]
            width = struct.unpack('<I', header[12:16])[0]
            
            raw_data = f.read()
            
    except Exception as e:
        print(f"读取文件失败: {e}")
        return

    # 针对 16-bit Float, 4通道 (R16G16B16A16_FLOAT) 的格式，每个像素 8 字节
    bytes_per_pixel = 8
    base_size = width * height * bytes_per_pixel
    
    if len(raw_data) < base_size:
        print(f"错误: 文件数据大小不匹配。可能不是 16-bit Float 4通道格式。")
        return
        
    print(f"正在处理: {os.path.basename(input_path)}")
    print(f"分辨率: {width}x{height}")

    # 提取基础层 (Base Mip Level)
    base_data = raw_data[:base_size]
    
    # 转换为 float16 矩阵
    img_1d = np.frombuffer(base_data, dtype=np.float16)
    img = img_1d.reshape((height, width, 4))

    # 边缘融合范围 (默认 10%)
    margin_x = int(width * margin_ratio)
    margin_y = int(height * margin_ratio)

    # 确保 margin 至少为 1，且不超过一半
    margin_x = max(1, min(margin_x, width // 2))
    margin_y = max(1, min(margin_y, height // 2))

    # 我们想要：中心区域完全不改变，只在边缘进行无缝过渡。
    # 算法思路：
    # 1. 创建一个与原图大小相同的画布，初始为原图。
    # 2. 我们将原图的左边缘和右边缘进行混合，上边缘和下边缘进行混合。
    # 3. 具体来说，我们将原图向左/右平移，只在边缘极小范围内（如 10%）与原图混合。
    
    # 更好的无缝化边缘算法 (Edge Cross-fade):
    # 对于左边缘 x in [0, margin_x]，它应该平滑过渡到右边缘的像素。
    # 也就是说，左边缘的像素 = 原图左边缘 * (1 - alpha) + 原图右边缘 * alpha
    # 右边缘的像素 = 原图右边缘 * (1 - alpha) + 原图左边缘 * alpha
    # 这样左右就能完美拼接，而中心区域 (margin_x 到 width-margin_x) 完全保持原样！
    
    img_f32 = img.astype(np.float32)
    result_f32 = img_f32.copy()
    
    # 处理左右边缘 (X轴)
    for x in range(margin_x):
        # alpha 从 0 到 0.5 (x=0时，左右各占50%，完美衔接；x=margin_x时，左边占100%，右边占0%)
        # 为了平滑，我们使用余弦平滑曲线
        t = x / margin_x  # 0 到 1
        # alpha_left 代表左侧像素保留的比例 (从 0.5 平滑过渡到 1.0)
        alpha_left = 0.5 + 0.5 * np.sin((t - 0.5) * np.pi)
        alpha_right = 1.0 - alpha_left
        
        # 左边缘混合
        left_pixel = img_f32[:, x, :]
        right_pixel = img_f32[:, width - 1 - x, :]
        
        result_f32[:, x, :] = left_pixel * alpha_left + right_pixel * alpha_right
        # 右边缘对称混合
        result_f32[:, width - 1 - x, :] = right_pixel * alpha_left + left_pixel * alpha_right

    # 处理上下边缘 (Y轴)
    for y in range(margin_y):
        t = y / margin_y
        alpha_top = 0.5 + 0.5 * np.sin((t - 0.5) * np.pi)
        alpha_bottom = 1.0 - alpha_top
        
        top_pixel = result_f32[y, :, :]
        bottom_pixel = result_f32[height - 1 - y, :, :]
        
        # 上边缘混合
        result_f32[y, :, :] = top_pixel * alpha_top + bottom_pixel * alpha_bottom
        # 下边缘对称混合
        result_f32[height - 1 - y, :, :] = bottom_pixel * alpha_top + top_pixel * alpha_bottom

    # 转回 float16
    result = result_f32.astype(np.float16)

    # 如果原文件包含 Mipmap，我们在这里将其移除并更新文件头
    if len(raw_data) > base_size:
        print("提示: 原文件包含 Mipmap，已自动移除。请在引擎中重新生成 Mipmap。")
        # 将 Mipmap 数量设为 1
        header[24:28] = struct.pack('<I', 1)
        # 移除 DDSD_MIPMAPCOUNT 标志 (0x20000)
        flags = struct.unpack('<I', header[4:8])[0]
        flags = flags & ~0x20000
        header[4:8] = struct.pack('<I', flags)

    # 写入新文件
    try:
        with open(output_path, 'wb') as f:
            f.write(magic)
            f.write(header)
            f.write(result.tobytes())
        print(f"成功! 已保存至: {output_path}\n")
    except Exception as e:
        print(f"保存文件失败: {e}")

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description="DDS 无缝贴图处理工具 (Float16专版)")
    parser.add_argument('files', nargs='+', help="需要处理的 DDS 文件路径")
    parser.add_argument('--margin', type=float, default=0.1, help="边缘过渡范围比例 (0.0 到 0.5 之间，默认 0.1 代表 10%)")
    
    args = parser.parse_args()
    
    print(f"当前设置的边缘过渡范围: {args.margin * 100:.1f}%\n")
        
    for file_path in args.files:
        process_dds(file_path, margin_ratio=args.margin)
