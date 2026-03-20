# AI Photo Deduper 🖼️✨

> 基于感知哈希（Perceptual Hashing）+ AI 视觉相似度的智能照片去重工具

## 功能特性

- 🔍 **感知哈希 (pHash)** — 对图片进行内容感知压缩，相似图片生成相同哈希
- 🤖 **AI 相似度检测** — 使用 `imagehash` + `PIL` 深度对比，精准识别近似照片
- 📊 **相似度报告** — 自动生成 HTML 可视化报告，标注重复组和删除建议
- ⚡ **批量处理** — 支持递归扫描整个文件夹，高效处理海量照片
- 🎯 **灵活阈值** — 可调整相似度阈值，平衡精确度与召回率

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 扫描当前目录
python dedup.py ./photos

# 生成 HTML 报告
python dedup.py ./photos --report

# 查看帮助
python dedup.py --help
```

## 使用示例

```bash
# 基本用法
python dedup.py /path/to/photos

# 高精度模式（更严格匹配）
python dedup.py /path/to/photos --threshold 5

# 生成可视化报告
python dedup.py /path/to/photos --report --output report.html

# 仅预览不删除
python dedup.py /path/to/photos --dry-run
```

## 工作原理

1. **图像预处理** — 统一缩放到相同尺寸（32x32），转为灰度
2. **DCT 哈希** — 对灰度图做离散余弦变换，提取频率特征
3. **哈希比较** — 计算两图哈希的海明距离（Hamming Distance）
4. **分组去重** — 按相似度阈值分组，智能选择保留项

## 技术栈

| 模块 | 用途 |
|------|------|
| `Pillow` | 图像加载与预处理 |
| `imagehash` | 多种感知哈希算法 |
| `scipy` | 矩阵运算加速 |
| `tqdm` | 进度条可视化 |

## 输出示例

```
📁 扫描目录: ./photos
🔍 找到图片: 1287 张
⏱️  处理耗时: 45.2 秒

📊 发现 23 组重复照片
🗑️  可释放空间: 1.23 GB

📋 详细报告已保存至: dedup_report_2026-03-20.html
```

## License

MIT
