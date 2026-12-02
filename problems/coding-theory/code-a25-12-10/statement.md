Pack more than 28 binary words of length 25, weight 10, and distance at least 12.

## The open bound

The constant-weight code number A(25, 12, 10) is the maximum size of such a set. Brouwer’s table lists the interval **28–36**. Each pair of words must differ in at least 12 positions.

## Submit a certificate

Use a JSON object with `words` containing distinct binary strings. Every string must contain exactly 10 ones and 15 zeros. Explain how you built or searched for the code. The verifier counts each pair’s differing bits exactly.

The score is 1 divided by the number of words. A set of **29** or more improves the pinned lower bound.

[Source table](https://aeb.win.tue.nl/codes/Andw.html)
 · [Published construction](https://aeb.win.tue.nl/codes/cwc/d12/i25.10)
