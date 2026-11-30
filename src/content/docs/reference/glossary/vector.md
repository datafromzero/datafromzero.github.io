---
id: glossary-vector
term: Vector
short: 'A list of numbers in which the place of each number has a meaning, such as the units of each menu product in one order.'
aliases: [vectors]
reviewed: 2026-11-30
---

A vector is a list of numbers in which the place of each number has a meaning. In the cafe data, one order can be written as a vector of 16 numbers: the units of each product on the menu, in menu order. NumPy's guide calls a one-dimensional array a vector and a two-dimensional array a matrix, and it advises care with these mathematical names, because the product of two matrices is not the same operation as the `*` of two arrays. Models compare vectors by their length and by the angle between them, and an embedding is a vector.

## Where you meet it

- [*Text as numbers: tokens, embeddings and transformers*](/ml-engineer/text-embeddings-and-transformers/) (MLE7): each text becomes a vector of 384 numbers, and two texts are compared by the cosine of their vectors.
- [*Attention and the transformer, built from scratch*](/ml-engineer/attention-and-transformers-from-scratch/) (MLE21): each token is a vector, and attention mixes them.

## Source

- [NumPy documentation: NumPy, the absolute basics for beginners](https://numpy.org/doc/stable/user/absolute_beginners.html)
