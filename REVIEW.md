# Adversarial review

An attempt to refute each headline claim before publishing. Every objection I could construct
is listed with how the data answers it. Claims that survived are the ones reported.

## Claim A: the failure mode shifts from order errors to set errors

- **"Your parser drops numbers, so 'set errors' are a parsing artifact."** The parser takes the
  integers from the last line that has any, and the direct condition returns a short space-
  separated list. If it dropped numbers, short lists would show set errors too - instead set
  errors are 0% at length 3 and 5 and only appear as lists grow, which tracks the model losing
  numbers, not the parser. The order/set split is an exact multiset comparison, so a preserved
  multiset in the wrong order is never miscounted as a set error.
- **"Duplicates in the input inflate set errors."** Duplicates are allowed but scored by exact
  multiset equality, so returning the right multiset (including repeats) in any order is an order
  error, not a set error. The set-error rise is genuine loss or invention of values.

## Claim B: CoT does not help sorting and hurts the small model

- **"CoT truncates at 384 tokens on long lists, so its answer is cut off."** Possible at length
  16, but the effect is present and significant at lengths where CoT completes: the 0.5B's CoT
  frontier is 3 versus a direct frontier of 5, driven by lengths 5 and 8 where the output is well
  within budget. The paired McNemar (rescue 8 vs sabotage 27) counts item-level flips, not
  truncations.
- **"This contradicts your arithmetic result, so one must be wrong."** They are consistent under
  a single account: CoT helps when the running state is small (a partial sum) and not when it is
  large (a partial list). The sorting task is exactly the case where the intermediate state is as
  big as the answer, so verbalizing it is as error-prone as the task - which is why CoT adds set
  errors here and removes arithmetic errors there.

## Claim C: accuracy falls with length and the small frontier is shorter

- **"n=40 per cell is small."** The frontiers are read off monotone curves with large gaps (the
  0.5B goes 0.70 at length 5 to 0.00 at length 12), so the coarse frontier ordering does not hinge
  on a marginal cell.

## Confounds checked

- Deterministic lists per length: every model and condition sees identical inputs, so
  CoT-vs-direct and model-vs-model are paired.
- Ground truth is Python's sorted(); exact scoring; error classes by exact multiset comparison;
  no judge.
- Greedy decoding, temperature 0, fixed seed: outputs are deterministic.

## What this does NOT claim

- Not that CoT is bad in general - companion studies show it helps arithmetic; the point is that
  its value depends on the size of the intermediate state.
- Not that these models cannot sort at all - they sort short lists well; the frontier and the
  mode shift describe where and how it breaks.
- Not a claim about larger models, other algorithms, or other prompt formats.
