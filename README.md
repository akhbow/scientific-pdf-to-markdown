# Scientific PDF to Markdown Converter (`scientific-pdf-to-markdown`)

[![Dr. Dwi Wahyu Prabowo, S.Si., M.Eng. | Fasilkom UNDA](https://img.shields.io/badge/Dr._Dwi_Wahyu_Prabowo%2C_S.Si.%2C_M.Eng.-Fasilkom_UNDA-0B2A4A?labelColor=A31F34)](https://bowo.staff.unda.ac.id) ![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

This Python tool converts research papers from PDF to Markdown (`.md`).

Use the output in literature reviews, Obsidian vaults, or AI/LLM ingestion pipelines for RAG and agentic research.

---

## Key Features

The converter writes equations as inline (`$...$`) or display (`$$...$$`) LaTeX for Obsidian (MathJax/KaTeX), VS Code, and GitHub. It writes tables in Markdown and filters out repeated header logos (such as IEEE Access banners) and running page footers.

- `marker` uses `marker-pdf`, Surya OCR, and Texify2 on a CUDA GPU to parse two-column layouts, equations, and complex tables.
- `pymupdf` uses `pymupdf4llm` for bulk conversion (~10-15 seconds per paper).
- `auto` tries fast extraction first and switches to `marker` when it detects a scanned PDF.

The converter extracts high-resolution figures, including diagrams, architecture schemes, spectrograms, and plots, to `<paper_stem>_images/`. It uses nearby captions such as `FIGURE 1.` or `Fig. 2:` for image alt text and percent-encodes relative image paths for CommonMark.

The converter stages Markdown and images in temporary `.part` paths before replacing existing output. Interruptions or out-of-memory errors during conversion leave previous conversions intact. Re-running a batch skips papers that already have Markdown output.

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
| `-e`, `--engine` | Engine choice: `auto`, `pymupdf`, `marker` | `pymupdf` |
| `--deep` | When `--engine auto` is used, force deep marker parsing | `False` |
| `--overwrite` | Force re-conversion of papers even if `.md` exists | `False` |

---

## Benchmark Example

Tested on *Farokhah et al. (IEEE Access 2023, 14 pages)*:
The converter reconstructed 5/5 formulas as LaTeX (`STFT`, `Accuracy`, `Precision`, `Recall`, `F1-Score`), recovered 13 Markdown tables, and extracted 22 figures with caption matching. The run took ~64 seconds on an NVIDIA GeForce RTX 3070.

---

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

## Author

**Dr. Dwi Wahyu Prabowo, S.Si., M.Eng.**  
Biomedical Signal Processing (EEG/BCI), Deep Learning, AI  
GitHub: [@akhbow](https://github.com/akhbow)
