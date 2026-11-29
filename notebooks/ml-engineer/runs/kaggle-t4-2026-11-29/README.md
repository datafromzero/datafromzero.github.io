# Kaggle T4 runs, 2026-11-29

Measured results of four ML Engineer deep-dive notebooks on a Kaggle GPU session. The lessons cite these files for every
GPU number. They are the results files the runs wrote, copied without change (renamed), and the CPU numbers of the lessons
come from separate CPU runs that are not stored here. There are two kinds: the files without a suffix, written through a
wrapper that patched the lesson cells for the GPU (the first section below), and the four `-v3` files, the lesson
notebooks themselves with only a timing harness and no patches (the section "The v3 runs").

## The run

- Date: 2026-11-29, in two Kaggle sessions (the times are UTC, from `environment.utc` in each file).
- GPU: 2 x Tesla T4, 15.64 GB each (14,911 MiB as PyTorch counts it), compute capability 7.5, driver 580.178.04. The notebooks
  used GPU 0 only. 4 CPUs (Intel Xeon at 2.00 GHz), 32.9 GB of RAM.
- Software: Python 3.13.16, PyTorch 2.11.0+cu130 (CUDA 13.0), `transformers` 5.24.1, `peft` 0.22.0 in the MLE24 files and
  0.21.2 in the others (not used there), `torchvision` 0.26.0+cu130, NumPy 2.1.3, SciPy 1.16.3, pandas 2.3.3. The MLE27 file
  lists `transformers` 5.20.2, which that notebook does not use. The models ran in `float32`.
- Models: `ibm-granite/granite-4.0-350m` and `ibm-granite/granite-4.0-1b` (IBM, Apache 2.0) at the revisions the lessons pin,
  and `HuggingFaceTB/SmolLM2-360M-Instruct` (Hugging Face, Apache 2.0) in MLE26a and MLE26b.

## The notebook build (the files without `-v3`)

The notebooks are the lesson notebooks in the parent folder with a Kaggle wrapper. The wrapper adds a first cell that records
the environment (`nvidia-smi`, versions) and starts a timer, and a last cell that writes the results file. For every other
cell it records the wall seconds (with `torch.cuda.synchronize()` before and after), the peak GPU memory of device 0
(`torch.cuda.max_memory_allocated` after a reset, in MiB), the process's peak RAM, and the printed text. The lesson cells keep
their order, seeds, prompts and markdown. The only changes are the ones that put the work on the GPU:

- MLE24: three cells now call `.to(DEVICE)` (the first-layer demo and the merged layer of unit 1, and the starter of
  Exercise 1). The model, the chat prompts and every training batch were already moved by the lesson notebook.
- MLE26a and MLE26b: `load` moves both models to the GPU (still `float32`), and `talk` and `read` move the prompt to the
  model's device. The lesson notebooks load the models on the CPU.
- MLE27: no lesson cell changed.

The exercise cells were left blank, so their cells print the not-started lines. MLE24, MLE26a and MLE26b have a switch in the
first cell: with `RUN_1B` true, the wrapper runs every lesson cell again after applying the lesson's own one-line switch to
`granite-4.0-1b`, so the file holds a 350M pass and a 1B pass (`pass` in each cell). The Kaggle copies of the notebooks are not
stored in the repository.

## Which file each lesson cites

| File | Session | Passes | Lesson |
|---|---|---|---|
| `MLE24-350m.json` | first (06:50) | 350M only, 21 code cells, 115.2 s | `fine-tuning-a-small-model` (MLE24) |
| `MLE24-350m-1b.json` | second (08:04) | 350M, 116.1 s, then 1B, 243.4 s | MLE24 |
| `MLE26a-350m.json` | first (07:00) | 350M only, 16 code cells, 297.6 s | `evaluating-generative-models` (MLE26a) |
| `MLE26a-350m-1b.json` | second (09:25) | 350M, 310.0 s, then 1B, 425.9 s | MLE26a |
| `MLE26b-350m.json` | first (07:16) | 350M only, 14 code cells, 318.3 s | `judge-biases-and-sample-size` (MLE26b) |
| `MLE26b-350m-1b.json` | second (08:42) | 350M, 321.3 s, then 1B, 576.2 s | MLE26b |
| `MLE27.json` | first (06:40) | one pass, 16 code cells, 26.3 s | `gpus-on-free-tiers` (MLE27) |
| `MLE27-v3.json` | third run (19:14) | one pass, 16 code cells, 31.3 s | MLE27 |
| `MLE24-v3.json` | third run (19:21) | 350M only, 21 code cells, 111.6 s | MLE24 |
| `MLE26a-v3.json` | third run (19:33) | 350M only, 16 code cells, 292.3 s | MLE26a |
| `MLE26b-v3.json` | third run (19:46) | 350M only, 14 code cells, 295.5 s | MLE26b |

`MLE26a-350m-1b.json` is the complete rerun after the fix of commit 533d3a1 (the order-resampled AUC skips resamples that
hold one kind of note). The first 1B attempt of that notebook stopped at a division by zero and its file is not stored and not
used.

## The v3 runs (the `-v3` files)

Four more runs on 2026-11-29, in the evening (UTC; the `utc` of each file's first cell: 19:14:57, 19:21:59, 19:33:38 and
19:46:09; each file was written a few minutes later). They run the lesson notebooks in the parent folder as they now stand,
with a timing harness (a first cell that records the environment and starts a timer, a timing record for every other cell, and
a last cell that writes the file) and **no patches**: the notebooks had been made GPU-ready themselves, so the cells that the
wrapper above had to patch (the `.to(DEVICE)` lines of MLE24, the `load`, `talk` and `read` of MLE26a and MLE26b) run as
they are, and MLE27 also carries the deterministic settings of its unit 4 (`CUBLAS_WORKSPACE_CONFIG=":4096:8"` in the setup
cell on a GPU session, `torch.use_deterministic_algorithms(True)` and `torch.backends.cudnn.benchmark = False` in unit 4).
The exercise cells were left blank. All four are 350M only (`run_1b` false; MLE27 has no model), with no errors.

- Machine and software, as in the first runs: 2 x Tesla T4 (14,911 MiB each as PyTorch counts it), driver 580.178.04,
  Python 3.13.16, PyTorch 2.11.0+cu130, `transformers` 5.24.1 (5.20.2 listed in the MLE27 file, not used there), `peft`
  0.22.0 in the MLE24 file and 0.21.2 in the others (not used there), NumPy 2.1.3, SciPy 1.16.3, pandas 2.3.3, 4 CPUs, 32.9 GB
  of RAM; the notebooks used GPU 0 only. The files do not say whether the four runs were four Kaggle sessions or fewer.
- Totals and the card's peak (`gpu_peak_allocated_mib`): MLE27 31.3 s and 288.0 MiB, MLE24 111.6 s and 2,749.8 MiB, MLE26a
  292.3 s and 5,460.1 MiB, MLE26b 295.5 s and 5,460.1 MiB.
- Compared cell by cell with the earlier 350M runs: the printed text of the MLE24, MLE26a and MLE26b files is the same in
  every cell, apart from seconds and the process's RAM line (`peak memory`); in MLE24 three cells differ in numbers that are
  times or RAM (the per-request seconds `0.3` against `0.4`, and the training line `12 seconds in all, 0.23 seconds a step`).
  The MLE27 file differs from `MLE27.json` in its timings, its peaks and in the unit 4 cell (below).
- MLE27, cell 17 (unit 4), printed `52.3 kB`, `0.0 0.04347952455282211`, `0.0`, `0.0`, with no RuntimeError; `MLE27.json`, made
  without the settings, printed `0.03241918981075287 0.03342049568891525`, `0.0361609160900116`, `0.032921671867370605`.
  The other MLE27 cells moved too: cell 8 `{32: 0.58, 128: 0.17, 512: 0.07} 8.5 times` (first run 0.48, 0.14, 0.07 and
  7.1 times), cell 13 `float32 0.82 0.5 s` and `bf16 0.819 9.8 s` (first run 0.5 s and 3.0 s), cell 15
  `float16 with a scaler 0.82 2.4 s` (first run 2.9 s), and the card's peak 288.0 MiB (first run 240.3). The v3 notebook
  sets `CUBLAS_WORKSPACE_CONFIG` for the whole session, so its timings come from another configuration than the first run's,
  and the `bf16` time is not stable between the two runs (the cell has no warm-up epoch); one run each cannot say why.

**Caveat: the environment fields.** Each v3 file has `cuda_initialized_when_this_cell_ran` and, for MLE27,
`cublas_workspace_config_at_start`. The MLE27 file records `true` and `":4096:8"` for its first cell (the harness's notes had
predicted `false` and `null`). So CUDA had already started, and the
variable was already set, when the harness cell ran; a kernel that had run the notebook before would show this, and the
file does not say what ran before. That run therefore cannot show that setting the variable in the setup cell, before CUDA
starts, is what made it take effect, and it says nothing about when a setting takes effect: the lessons say no more about
that than the PyTorch and NVIDIA pages they cite. The result itself (the exact resume 0.0 with the settings on) stands as
measured. The same would hold for the deterministic switch of unit 4, which a kernel that had run unit 4 before would
already have on during units 1 and 3. The MLE24, MLE26a and MLE26b v3 files record `cuda_initialized_when_this_cell_ran: true`
too, because both the first-run files and the v3 files show the models already on the card (1,344.2 MiB allocated for MLE24,
2,729.7 for MLE26a and MLE26b) when the first cell ended; those notebooks set no CUDA variable, so no claim rests on it.

## Reading a file

- `summary` has, per pass, the lesson cells run, the total `seconds`, the errors and the peak `gpu_peak_allocated_mib`.
- `cells` has one record per executed cell: `lesson_cell` (the cell number in the lesson notebook, `null` for the wrapper's
  own cells), `pass`, `seconds`, `gpu_peak_allocated_mib`, `process_peak_rss_mib` and `stdout`.
- GPU memory is in MiB (1,048,576 bytes): 2,749.8 MiB is 2.88 GB. The line `peak memory ... MB` that a lesson notebook prints
  is the process's RAM (`resource.getrusage`), not the card's memory.
- The two sessions are separate runs: the 350M pass of the second session is a repeat of the first session's run, and the
  `-v3` files are a third run of the same notebooks.
- A v3 file also has, in `environment`, `cuda_initialized_when_this_cell_ran`, `cublas_workspace_config_at_start`,
  `cublas_workspace_config_when_filled` and `cublas_workspace_config_at_end` (see the caveat above).

## Checked for personal data

The files, the `-v3` ones included (checked by a search for e-mail addresses, user names, tokens and home paths on 2026-11-29),
hold only `nvidia-smi` output, library versions, hardware names, the printed text of the lesson cells, and library
warnings. They hold no user name, e-mail address, token or path other than `/kaggle/working` and the library folders.
