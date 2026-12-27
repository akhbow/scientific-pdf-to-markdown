# Scientific PDF to Markdown Converter (`scientific-pdf-to-markdown`)

[![Dr. Dwi Wahyu Prabowo, S.Si., M.Eng. | Fasilkom UNDA](https://img.shields.io/badge/Dr._Dwi_Wahyu_Prabowo%2C_S.Si.%2C_M.Eng.-Fasilkom_UNDA-0B2A4A?labelColor=A31F34)](https://bowo.staff.unda.ac.id) ![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

A production-grade Python tool designed to convert academic research papers (PDF) into high-fidelity Markdown (`.md`) without losing technical information. It reconstructs mathematical equations into pure LaTeX (`$...$` and `$$...$$`), recovers native Markdown tables, and extracts figures/plots with automatic caption detection and relative markdown linking.

Built for researchers, academic literature reviews, Obsidian vaults, and AI/LLM ingestion pipelines (RAG, agentic research).

---

## Key Features

- **Mathematical Formula Reconstruction (LaTeX)**: Converts complex math equations into clean, formal LaTeX syntax (`$$...$$` display blocks and `$...$` inline math) that render natively in Obsidian (MathJax/KaTeX), VS Code, and GitHub.
- **Dual-Engine Architecture**:
  - **`marker` (Deep Learning Scientific Mode)**: Powered by `marker-pdf` + Surya OCR + Texify2 on CUDA GPU. Accurately parses 2-column layouts, deep mathematical equations, and complex tables.
  - **`pymupdf` (Fast / Triage Mode)**: Powered by `pymupdf4llm`. Lightweight and fast (~10–15s per paper) for bulk corpus ingestion.
  - **`auto` Mode**: Uses fast extraction by default and alerts or escalates when scanned PDFs are detected.
- **High-Resolution Figure Extraction**:
  - Automatically extracts research diagrams, architecture schemes, spectrograms, and plots into a sibling assets directory (`<paper_stem>_images/`).
  - Matches nearest figure captions (`FIGURE 1.`, `Fig. 2:`) as image alt-text.
  - URL-safe percent-encoding for seamless CommonMark rendering.
- **Publisher Noise Filtering**: Filters out repetitive header logos (e.g., IEEE Access banners) and running page footers.
- **Atomic Staging Safety (`.part`)**: Writes images and markdown into temporary staging files before swapping. An interrupted conversion or out-of-memory error will never corrupt previously good conversions.
- **Batch Processing with Auto-Resume**: Skips already-converted papers automatically. Re-running a batch command safely continues where it left off.

---

## Installation

Ensure you have Python 3.10+ installed. For full deep-learning LaTeX math extraction, a CUDA-capable GPU (e.g., NVIDIA RTX) is recommended.

```bash
git clone https://github.com/akhbow/scientific-pdf-to-markdown.git
cd scientific-pdf-to-markdown
pip install -r requirements.txt
```

---

## Usage

### 1. Convert a Single Paper (with Deep LaTeX Math)
```bash
python pdf_to_markdown.py -i path/to/paper.pdf -o output_dir -e marker
```

### 2. Batch Convert an Entire Folder of Papers
```bash
python pdf_to_markdown.py -i path/to/papers_folder -o output_dir -e marker
```

### 3. Fast Triage Mode (Bulk Ingestion)
```bash
python pdf_to_markdown.py -i path/to/papers_folder -o output_dir -e pymupdf
```

### 4. Overwrite Existing Conversions
By default, the script skips papers that already have a corresponding `.md` file in the output directory. To force re-conversion:
```bash
python pdf_to_markdown.py -i path/to/papers_folder -o output_dir --overwrite
```

---

## Output Layout

For every converted paper, the script produces:
```
output_dir/
├── Paper_2024_Example_Title.md
└── Paper_2024_Example_Title_images/
    ├── 0004-11.png
    ├── 0005-04.png
    └── ...
```

Inside `Paper_2024_Example_Title.md`, images are embedded directly:
```markdown
![FIGURE 2. Proposed model architecture.](Paper_2024_Example_Title_images/0005-04.png)
```

---

## CLI Options

| Flag | Description | Default |
| :--- | :--- | :--- |
| `-i`, `--input` | Path to a single PDF file or directory containing PDFs | *(Required)* |
| `-o`, `--output` | Output directory for markdown files and image folders | `./markdown_papers` |
| `-e`, `--engine` | Engine choice: `auto`, `pymupdf`, `marker` | `auto` |
| `--deep` | When `--engine auto` is used, force deep marker parsing | `False` |
| `--overwrite` | Force re-conversion of papers even if `.md` exists | `False` |

---

## Benchmark Example

Tested on *Farokhah et al. (IEEE Access 2023, 14 pages)*:
- **Math Equations**: 5/5 formulas reconstructed as pure LaTeX (`STFT`, `Accuracy`, `Precision`, `Recall`, `F1-Score`).
- **Tables**: 13 tables reconstructed into native Markdown tables.
- **Figures**: 22 scientific figures extracted with caption matching.
- **Execution Time**: ~64s on NVIDIA GeForce RTX 3070.

---

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

## Author

**Dr. Dwi Wahyu Prabowo, S.Si., M.Eng.**  
Biomedical Signal Processing (EEG/BCI), Deep Learning, AI  
GitHub: [@akhbow](https://github.com/akhbow)
