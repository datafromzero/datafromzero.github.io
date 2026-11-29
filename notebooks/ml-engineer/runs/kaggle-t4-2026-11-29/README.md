# Kaggle T4 runs, 2026-11-29

Measured results of four ML Engineer deep-dive notebooks on a Kaggle GPU session. The lessons cite these files for every
GPU number. They are the results files the runs wrote, copied without change (renamed), and the CPU numbers of the lessons
come from separate CPU runs that are not stored here.

## The run

- Date: 2026-11-29, in two Kaggle sessions (the times are UTC, from `environment.utc` in each file).
- GPU: 2 x Tesla T4, 15.64 GB each (14,911 MiB as PyTorch counts it), compute capability 7.5, driver 580.178.04. The notebooks
  used GPU 0 only. 4 CPUs (Intel Xeon at 2.00 GHz), 32.9 GB of RAM.
- Software: Python 3.13.16, PyTorch 2.11.0+cu130 (CUDA 13.0), `transformers` 5.24.1, `peft` 0.22.0 in the MLE24 files and
  0.21.2 in the others (not used there), `torchvision` 0.26.0+cu130, NumPy 2.1.3, SciPy 1.16.3, pandas 2.3.3. The MLE27 file
  lists `transformers` 5.20.2, which that notebook does not use. The models ran in `float32`.
- Models: `ibm-granite/granite-4.0-350m` and `ibm-granite/granite-4.0-1b` (IBM, Apache 2.0) at the revisions the lessons pin,
  and `HuggingFaceTB/SmolLM2-360M-Instruct` (Hugging Face, Apache 2.0) in MLE26a and MLE26b.

## The notebook build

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

`MLE26a-350m-1b.json` is the complete rerun after the fix of commit 533d3a1 (the order-resampled AUC skips resamples that
hold one kind of note). The first 1B attempt of that notebook stopped at a division by zero and its file is not stored and not
used.

## Reading a file

- `summary` has, per pass, the lesson cells run, the total `seconds`, the errors and the peak `gpu_peak_allocated_mib`.
- `cells` has one record per executed cell: `lesson_cell` (the cell number in the lesson notebook, `null` for the wrapper's
  own cells), `pass`, `seconds`, `gpu_peak_allocated_mib`, `process_peak_rss_mib` and `stdout`.
- GPU memory is in MiB (1,048,576 bytes): 2,749.8 MiB is 2.88 GB. The line `peak memory ... MB` that a lesson notebook prints
  is the process's RAM (`resource.getrusage`), not the card's memory.
- The two sessions are separate runs: the 350M pass of the second session is a repeat of the first session's run.

## Checked for personal data

The files hold only `nvidia-smi` output, library versions, hardware names, the printed text of the lesson cells, and library
warnings. They hold no user name, e-mail address, token or path other than `/kaggle/working` and the library folders.
