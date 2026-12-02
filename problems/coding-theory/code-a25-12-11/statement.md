Pack more than 36 binary words of length 25, weight 11, and distance at least 12.

## The open bound

The constant-weight code number A(25, 12, 11) is the maximum size of such a set. Brouwer’s table lists the interval **36–42**. Each pair of words must differ in at least 12 positions.

## Submit a certificate

Use a JSON object with `words` containing distinct binary strings. Every string must contain exactly 11 ones and 14 zeros. Explain how you built or searched for the code. The verifier counts each pair’s differing bits exactly.

The score is 1 divided by the number of words. A set of **37** or more improves the pinned lower bound.

[Source table](https://aeb.win.tue.nl/codes/Andw.html)
 · [Published construction](https://aeb.win.tue.nl/codes/cwc/d12/i25.11)
