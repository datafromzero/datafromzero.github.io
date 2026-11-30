---
id: glossary-adam
term: Adam
short: 'An optimizer that keeps two running averages for each number a network learns, so every step is about one learning rate long.'
aliases: [Adam optimizer]
reviewed: 2026-11-30
---

Adam is an optimizer, the rule that moves a network's numbers at each training step. For each number it keeps two running averages, one of its recent slopes and one of its recent squared slopes, and it moves the number by the learning rate times the first divided by the square root of the second. So each step is about one learning rate long whatever the size of the slope, where plain SGD moves a number by the learning rate times its slope. The price is two more numbers kept for every number the network learns. The paper that introduced it and PyTorch both give 0.001 as the usual learning rate to start from.

## Where you meet it

- [*Training deep models well: regularization and transfer learning*](/ml-engineer/deep-learning-training-practice/) (MLE6): SGD and Adam on one network, epoch by epoch, and the update written out.
- [*Attention and the transformer, built from scratch*](/ml-engineer/attention-and-transformers-from-scratch/) (MLE21): the optimizer of the tiny transformer.
- [*Fine-tuning a small model with LoRA, for real*](/ml-engineer/fine-tuning-a-small-model/) (MLE24): the optimizer that moves the two small LoRA matrices.
- [*GPUs on free tiers: Colab and Kaggle in practice*](/ml-engineer/gpus-on-free-tiers/) (MLE27): its two averages count toward the memory of training.

## Source

- [Kingma and Ba, Adam: A Method for Stochastic Optimization (ICLR 2015)](https://arxiv.org/abs/1412.6980)
- [PyTorch documentation: torch.optim.Adam](https://docs.pytorch.org/docs/2.15/generated/torch.optim.Adam.html)
