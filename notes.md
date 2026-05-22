@author: Eshanka Ruhunuhewa - 2026
# Benefits Reconciliation Core: Notes

## 1. Problem solving
The core conflict resolution engine operates on a deterministic, weighted hierarchy based on the reliability of the source data:
- EDI (Weight: 0.9): Treated as the highest fidelity source because it relies on standard, machine-to-machine structured formats.
- Portal (Weight: 0.7): Treated as a medium fidelity source. While structured via html, portal schemas are often unaligned or subject to undocumented changes.
- Transcript (Weight: 0.5): Treated as the lowest fidelity source. Extracting fields from unstructured human language via rigid regex makes it inherently error-prone.

When sources conflict, the engine automatically defers to the proposed value supplied by the source with the highest base weight to ensure the most reliable format dictates the outcome.

## 2. Method used
 It outputs a dynamic confidence score between 0.0 - 1.0 for every reconciled field based on the following logic:

- Base Score: The maximum base weight among the sources that support the winning value.
- Agreement Policy (Bonus): If multiple sources agree on the exact same value, the score increases using a probabilistic combination: `final_score = 1.0 - (miss_prob_1 * miss_prob_2 * ...)`. Example: EDI (0.9) and Portal (0.7) agree on coverage. `1.0 - (0.1 * 0.3) = 0.97`
- Conflict Policy (Penalty): If a conflict is detected, the engine adopts the highest base weight but subtracts 0.2 points for every conflicting source. Example: EDI (0.9) says True, Portal (0.7) says False. Score is `0.9 - (0.2 * 1) = 0.70`.

## 3. AI Tooling Usage
The development of this deterministic core was accelerated using **GitHub Copilot**. The AI agent was responsible for:
- Documenting the architecture and implementation in `notes.md`.
- Creating and structuring synthetic data.
- Accelerating the overall coding effort, including adapting the parsers to handle PDF-compliant HTML markup for portal data.
- Writing README.md file

## 4. Future improvements

- If a LLM was to be used the one of the best places would be for parsing the transcipt, since language can be varied by a lot of things and would be prone to lot of error if we stick to just a regex and string splitting approach.
- Also a good place would be using an LLM as fallback for extracting information in cases where the regex or html structure breaks, or could even grab semantic meaning of sentences if the information wouldn't have strict digits in the sentence.
- For the portal/dom type data, even a minor ui change could break the regex system, so utilizing a more prominante framework like beautifulsoup could be beneficial and more accurate.
- This is also not scalable, if more features increase we need to move to a ML model that will give a more robust probability score which we can use as the deterministic score.
- Could work more on code base optimizations to get rid of clutter code maintain a clear code base.