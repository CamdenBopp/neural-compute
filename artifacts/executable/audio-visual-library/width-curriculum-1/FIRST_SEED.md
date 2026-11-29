# First mixed-width seed on the previously used visual tasks

The audio training examples redistributed the same sixteen data bits into symbols of different lengths, while retaining the token budget. For training seed 7101, the mixed-width adapter passed 1/8 unaided visual requests on the original cohort. The fixed-width adapter passed 2/8. Both passed 0/4 variable-width requests. The mixed-width model lost fixed-width task 112015 and gained no complete tasks. This cohort helped motivate the intervention; the separately reserved visual requests provide the independent comparison.

On the four variable-width requests the fixed-width adapter produced four compilable programs; the mixed-width one produced two. On the two that compiled under both conditions the measured development edit counts were identical. On 112015, the mixed-width generator requested a standalone pause using a forbidden zero-duration flash.

Task 112001 illustrates progress that the binary task metric misses. Under mixed-width training the final pauses for B, C and D became correct, and the spurious trailing flash disappeared. The generated A branch still used a short final pause. On all four singleton and sixteen ordered-pair inputs, the fixed-width program passed 0/20 and the mixed-width one passed 12/20. For every input, the mixed-width program's segment edit count equaled the number of occurrences of A. Every sequence containing A failed. These are short messages on one previously used fixed-width codebook. Neither model qualified on this task.

[Matched prompt, checkpoint and decoder checks](audio-7101-unaided-comparison.json) · [Every short-message execution](branch-check-112001/results.json) · [Training corpus controls](CORPUS.md)

## Completed reference-visible arm

The independent audit replayed the first mixed-width seed's outputs on all sixteen original visual requests (eight with and eight without a program example). With the same verified audio program visible, fixed- and mixed-width training solved exactly the same five visual tasks: two of four fixed-width and three of four variable-width. The frozen model also solved five, with a different fixed-width pair. Changing training widths produced no aggregate benefit on the original cohort in this condition. [Complete first-seed audit](audio-7101-audit.json)

## Fresh unaided visual comparison

On the eight independently reserved visual codebooks, seed 7101 solved the same one fixed-width task after either curriculum. Both curricula passed 1/8 versus 0/8 for the base; all three passed 0/4 variable-width tasks. The six successful messages had exactly the expected frame times, pixel values and completion text under both training curricula. [Fresh mixed-width trials](fresh-visual/mixed-7101/results.json) · [Frame-level comparison](fresh-visual/mixed-7101-reference-frames.json)

On the four fresh variable-width codebooks, mixed-width training increased compilable first attempts from 1/4 to 3/4 in seed 7101. Running A, B, C and D separately across the four tasks gave 7/16 accepted singleton inputs, counting an uncompiled program as producing zero. Fixed-width training gave 3/16 and the frozen base gave 7/16. Short-input recovery did not produce a newly accepted complete task. The training transformation preserves sixteen total bits across four words (lengths 3,4,4,5); both reserved variable-width cohorts use fifteen (lengths 3,3,4,5). The negative task-level result therefore includes a shift in the number of three-bit words and total bits. [Measured singleton outputs](fresh-visual/singleton-pauses/mixed-7101/results.json) · [Training partitions](partitions.json)
