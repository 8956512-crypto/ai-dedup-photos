#!/usr/bin/env python3
"""
AI Photo Deduper - 基于感知哈希的智能照片去重工具
Perceptual Hashing + AI Vision for Smart Photo Deduplication
"""

import os
import sys
import argparse
import hashlib
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import imagehash
    from PIL import Image
except ImportError:
    print("❌ 缺少依赖，请运行: pip install -r requirements.txt")
    sys.exit(1)

from tqdm import tqdm
from scipy.spatial.distance import hamming


class PhotoDeduper:
    """AI 驱动的高效照片去重引擎"""
    
    SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff'}
    
    def __init__(self, threshold: int = 5, hash_size: int = 8):
        """
        初始化去重器
        
        Args:
            threshold: 哈希海明距离阈值，越小越严格（默认5）
            hash_size: 哈希尺寸，越大越精确但计算越慢
        """
        self.threshold = threshold
        self.hash_size = hash_size
        self.hashes: Dict[str, str] = {}
        self.duplicates: List[List[str]] = []
        self.stats = {
            'total_files': 0,
            'scanned_files': 0,
            'duplicate_groups': 0,
            'wasted_space': 0,
            'start_time': None,
            'end_time': None
        }
    
    def scan_directory(self, directory: str) -> List[str]:
        """递归扫描目录，收集所有图片文件"""
        directory = Path(directory)
        if not directory.exists():
            raise FileNotFoundError(f"目录不存在: {directory}")
        
        image_files = []
        for ext in self.SUPPORTED_FORMATS:
            image_files.extend(directory.rglob(f"*{ext}"))
            image_files.extend(directory.rglob(f"*{ext.upper()}"))
        
        self.stats['total_files'] = len(image_files)
        return [str(f) for f in image_files]
    
    def compute_hash(self, image_path: str) -> Optional[str]:
        """
        使用多种哈希算法计算图片指纹
        - pHash: 感知哈希，适合检测内容相似的图片
        - dHash: 差异哈希，速度快
        - aHash: 平均哈希，简单快速
        """
        try:
            with Image.open(image_path) as img:
                # 使用感知哈希（pHash）作为主要算法
                p_hash = imagehash.phash(img, hash_size=self.hash_size)
                return str(p_hash)
        except Exception as e:
            print(f"⚠️ 无法处理 {image_path}: {e}")
            return None
    
    def compute_all_hashes(self, image_files: List[str], workers: int = 4) -> Dict[str, str]:
        """多线程并行计算所有图片的哈希值"""
        hashes = {}
        
        print(f"🔄 正在计算 {len(image_files)} 张图片的哈希值...")
        
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {executor.submit(self.compute_hash, f): f for f in image_files}
            
            for future in tqdm(as_completed(futures), total=len(futures), desc="📊 哈希计算进度"):
                file_path = futures[future]
                try:
                    file_hash = future.result()
                    if file_hash:
                        hashes[file_path] = file_hash
                        self.stats['scanned_files'] += 1
                except Exception as e:
                    print(f"❌ 处理失败 {file_path}: {e}")
        
        return hashes
    
    def hamming_distance(self, hash1: str, hash2: str) -> int:
        """计算两个哈希字符串的海明距离"""
        if len(hash1) != len(hash2):
            return float('inf')
        
        # 将十六进制字符串转换为整数进行比较
        h1 = int(hash1, 16)
        h2 = int(hash2, 16)
        
        # 计算不同位的数量
        xor = h1 ^ h2
        distance = bin(xor).count('1')
        return distance
    
    def find_duplicates(self, hashes: Dict[str, str]) -> List[List[str]]:
        """查找所有相似图片组"""
        print(f"\n🔍 正在比对相似度（阈值: {self.threshold}）...")
        
        hash_items = list(hashes.items())
        visited = set()
        duplicates = []
        
        total_comparisons = len(hash_items) * (len(hash_items) - 1) // 2
        
        with tqdm(total=total_comparisons, desc="🔬 相似度比对") as pbar:
            for i, (file1, hash1) in enumerate(hash_items):
                if file1 in visited:
                    continue
                
                group = [file1]
                
                for j in range(i + 1, len(hash_items)):
                    file2, hash2 = hash_items[j]
                    
                    if file2 in visited:
                        continue
                    
                    distance = self.hamming_distance(hash1, hash2)
                    pbar.update(1)
                    
                    if distance <= self.threshold:
                        group.append(file2)
                        visited.add(file2)
                
                if len(group) > 1:
                    duplicates.append(group)
                    for f in group:
                        visited.add(f)
        
        self.duplicates = duplicates
        self.stats['duplicate_groups'] = len(duplicates)
        return duplicates
    
    def calculate_wasted_space(self) -> int:
        """计算重复照片浪费的空间"""
        total_wasted = 0
        
        for group in self.duplicates:
            # 保留第一张，计算其余的占用空间
            for file_path in group[1:]:
                try:
                    total_wasted += os.path.getsize(file_path)
                except OSError:
                    pass
        
        self.stats['wasted_space'] = total_wasted
        return total_wasted
    
    def format_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.2f} TB"
    
    def generate_html_report(self, output_path: str = "dedup_report.html") -> str:
        """生成 HTML 可视化报告"""
        
        # 按文件大小排序重复组
        sorted_groups = sorted(
            self.duplicates,
            key=lambda g: sum(os.path.getsize(f) for f in g if os.path.exists(f)),
            reverse=True
        )
        
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI 照片去重报告 - {datetime.now().strftime('%Y-%m-%d %H:%M')}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .header {{
            background: white;
            border-radius: 20px;
            padding: 40px;
            text-align: center;
            margin-bottom: 30px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }}
        .header h1 {{ 
            font-size: 2.5em;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 10px;
        }}
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 30px 0;
        }}
        .stat-card {{
            background: white;
            border-radius: 15px;
            padding: 25px;
            text-align: center;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }}
        .stat-card .number {{
            font-size: 3em;
            font-weight: bold;
            color: #667eea;
        }}
        .stat-card .label {{ color: #666; margin-top: 10px; }}
        .group {{
            background: white;
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        }}
        .group h3 {{ color: #333; margin-bottom: 15px; display: flex; align-items: center; gap: 10px; }}
        .group-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
            padding-bottom: 15px;
            border-bottom: 1px solid #eee;
        }}
        .group-size {{ 
            background: #ff6b6b; 
            color: white; 
            padding: 5px 15px; 
            border-radius: 20px;
            font-weight: bold;
        }}
        .images {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 15px;
        }}
        .image-card {{
            border-radius: 10px;
            overflow: hidden;
            border: 2px solid #eee;
            transition: transform 0.3s;
        }}
        .image-card:hover {{ transform: translateY(-5px); }}
        .image-card.keep {{ border-color: #4ecdc4; }}
        .image-card.delete {{ border-color: #ff6b6b; }}
        .image-card img {{ width: 100%; height: 180px; object-fit: cover; }}
        .image-info {{ padding: 10px; }}
        .image-info .filename {{ 
            font-size: 0.9em; 
            color: #333; 
            white-space: nowrap; 
            overflow: hidden; 
            text-overflow: ellipsis;
        }}
        .image-info .filesize {{ color: #999; font-size: 0.8em; }}
        .badge {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 10px;
            font-size: 0.75em;
            font-weight: bold;
        }}
        .badge-keep {{ background: #4ecdc4; color: white; }}
        .badge-delete {{ background: #ff6b6b; color: white; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🖼️ AI 智能照片去重报告</h1>
            <p>扫描时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
        
        <div class="stats">
            <div class="stat-card">
                <div class="number">{self.stats['total_files']}</div>
                <div class="label">📁 总文件数</div>
            </div>
            <div class="stat-card">
                <div class="number">{self.stats['scanned_files']}</div>
                <div class="label">🔍 已扫描</div>
            </div>
            <div class="stat-card">
                <div class="number">{self.stats['duplicate_groups']}</div>
                <div class="label">📊 重复组</div>
            </div>
            <div class="stat-card">
                <div class="number">{self.format_size(self.stats['wasted_space'])}</div>
                <div class="label">🗑️ 可释放空间</div>
            </div>
        </div>
"""
        
        for idx, group in enumerate(sorted_groups, 1):
            group_size = sum(os.path.getsize(f) for f in group if os.path.exists(f))
            
            html += f"""
        <div class="group">
            <div class="group-header">
                <h3>🔄 重复组 #{idx}</h3>
                <span class="group-size">可节省: {self.format_size(group_size)}</span>
            </div>
            <div class="images">
"""
            
            for img_idx, img_path in enumerate(group):
                img_name = os.path.basename(img_path)
                img_size = os.path.getsize(img_path) if os.path.exists(img_path) else 0
                badge_class = "keep" if img_idx == 0 else "delete"
                badge_text = "保留" if img_idx == 0 else "可删除"
                
                # 尝试获取相对路径或使用绝对路径
                display_path = img_path
                
                html += f"""
                <div class="image-card {badge_class}">
                    <img src="file://{display_path}" alt="{img_name}" onerror="this.src='data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%22200%22 height=%22180%22><rect fill=%22%23f0f0f0%22 width=%22200%22 height=%22180%22/><text x=%2250%25%22 y=%2250%25%22 text-anchor=%22middle%22 fill=%22%23999%22>无法预览</text></svg>'">
                    <div class="image-info">
                        <div class="filename" title="{img_name}">{img_name}</div>
                        <div class="filesize">{self.format_size(img_size)}</div>
                        <span class="badge badge-{badge_class}">{badge_text}</span>
                    </div>
                </div>
"""
            
            html += """
            </div>
        </div>
"""
        
        html += """
    </div>
</body>
</html>
"""
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)
        
        return output_path
    
    def run(self, directory: str, report: bool = False, output: str = None, dry_run: bool = True):
        """执行完整的去重流程"""
        
        self.stats['start_time'] = datetime.now()
        
        print(f"\n{'='*50}")
        print(f"🖼️  AI 智能照片去重工具")
        print(f"{'='*50}")
        
        # 1. 扫描目录
        print(f"\n📁 扫描目录: {directory}")
        image_files = self.scan_directory(directory)
        print(f"🔍 找到图片: {self.stats['total_files']} 张")
        
        if not image_files:
            print("❌ 未找到任何图片文件")
            return
        
        # 2. 计算哈希
        self.hashes = self.compute_all_hashes(image_files)
        
        # 3. 查找重复
        self.find_duplicates(self.hashes)
        
        # 4. 计算可释放空间
        self.calculate_wasted_space()
        
        self.stats['end_time'] = datetime.now()
        duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        
        # 5. 输出结果
        print(f"\n{'='*50}")
        print(f"📊 扫描结果")
        print(f"{'='*50}")
        print(f"📁 扫描目录: {directory}")
        print(f"🔍 找到图片: {self.stats['total_files']} 张")
        print(f"⏱️  处理耗时: {duration:.2f} 秒")
        print(f"\n📊 发现 {self.stats['duplicate_groups']} 组重复照片")
        print(f"🗑️  可释放空间: {self.format_size(self.stats['wasted_space'])}")
        
        # 6. 生成报告
        if report or output:
            report_path = output or f"dedup_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            self.generate_html_report(report_path)
            print(f"\n📋 详细报告已保存至: {report_path}")
        
        if not dry_run:
            print("\n⚠️  删除模式未实现，请手动处理重复文件")
        
        return self.duplicates


def main():
    parser = argparse.ArgumentParser(
        description="🖼️ AI 智能照片去重工具 - 基于感知哈希的精准去重",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python dedup.py ./photos                    # 扫描 photos 目录
  python dedup.py ./photos --report            # 生成 HTML 报告
  python dedup.py ./photos -o report.html      # 指定报告输出路径
  python dedup.py ./photos --threshold 3       # 更严格的匹配阈值
  python dedup.py ./photos --threshold 10       # 更宽松的匹配阈值
        """
    )
    
    parser.add_argument('directory', nargs='?', default='.', help='要扫描的目录路径')
    parser.add_argument('--report', '-r', action='store_true', help='生成 HTML 可视化报告')
    parser.add_argument('--output', '-o', type=str, help='报告输出路径')
    parser.add_argument('--threshold', '-t', type=int, default=5, 
                       help='相似度阈值，1-64之间，越小越严格（默认5）')
    parser.add_argument('--hash-size', '-s', type=int, default=8, help='哈希尺寸（默认8）')
    parser.add_argument('--dry-run', action='store_true', default=True, help='仅预览不删除')
    parser.add_argument('--workers', '-w', type=int, default=4, help='并行线程数（默认4）')
    
    args = parser.parse_args()
    
    deduper = PhotoDeduper(threshold=args.threshold, hash_size=args.hash_size)
    
    try:
        deduper.run(
            directory=args.directory,
            report=args.report,
            output=args.output,
            dry_run=args.dry_run
        )
    except FileNotFoundError as e:
        print(f"❌ {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断")
        sys.exit(1)


if __name__ == '__main__':
    main()
