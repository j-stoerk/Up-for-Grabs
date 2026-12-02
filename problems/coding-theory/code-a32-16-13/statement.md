Pack more than 25 binary words of length 32, weight 13, and distance at least 16.

## The open bound

The constant-weight code number A(32, 16, 13) is the maximum size of such a set. Brouwer’s table lists the interval **25–26**. Each pair of words must differ in at least 16 positions.

## Submit a certificate

Use a JSON object with `words` containing distinct binary strings. Every string must contain exactly 13 ones and 19 zeros. Explain how you built or searched for the code. The verifier counts each pair’s differing bits exactly.

The score is 1 divided by the number of words. A set of **26** or more improves the pinned lower bound.

[Source table](https://aeb.win.tue.nl/codes/Andw.html)
 · [Published construction](https://aeb.win.tue.nl/codes/cwc/d16/a32.16.13.25)
