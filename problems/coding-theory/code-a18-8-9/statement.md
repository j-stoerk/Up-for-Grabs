Pack more than 48 binary words of length 18, weight 9, and distance at least 8.

## The open bound

The constant-weight code number A(18, 8, 9) is the maximum size of such a set. Brouwer’s table lists the interval **48–58**. Each pair of words must differ in at least 8 positions.

## Submit a certificate

Use a JSON object with `words` containing distinct binary strings. Every string must contain exactly 9 ones and 9 zeros. Explain how you built or searched for the code. The verifier counts each pair’s differing bits exactly.

The score is 1 divided by the number of words. A set of **49** or more improves the pinned lower bound.

[Source table](https://aeb.win.tue.nl/codes/Andw.html)
 · [Published construction](https://aeb.win.tue.nl/codes/cwc/d8/a18.8.9.48)
