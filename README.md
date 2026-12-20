# Albanian NER for administrative and parliamentary text

A gold-standard named entity recognition (NER) test set for Albanian institutional text, with the annotation guidelines, the data-processing scripts and the evaluation notebooks used in the MSc thesis *Named Entity Recognition for Albanian: Modeling Albania-Specific Entities in a Low-Resource Setting* (Megiola Kelaj, University of New York Tirana, 2026).

**On the Hugging Face Hub:** dataset [Megiola/albanian-admin-ner-test](https://huggingface.co/datasets/Megiola/albanian-admin-ner-test) | model [Megiola/albanian-ner-mdeberta-v3-wikiann](https://huggingface.co/Megiola/albanian-ner-mdeberta-v3-wikiann)

## The test set

| | |
|---|---|
| Sentences | 691 (693 drawn, 2 marked SKIP) |
| Tokens | 19,370 |
| Entities | 588: ORG 316, LOC 136, PER 94, MISC 42 |
| Sentences without entities | 401 |
| Countries | Albania 558, Kosovo 109, North Macedonia 24 sentences |
| Document types | transcripts 480, reports 89, laws 51, other 42, strategies 29 |
| Sources | opendata.gov.al and the document archives of the parliaments of Albania, Kosovo and North Macedonia |

The test sentences come from 18 documents. The training side of the corpus (35 documents, 21,988 unannotated sentences) was split off by document, so no document contributes to both sides. data/split_documents.csv lists all 53 documents, which side each one is on, and the site it came from.

Entity types follow CoNLL-2003 (PER, ORG, LOC, MISC), with Albanian-specific rules for inflected names, linking articles, acronyms with case suffixes (`BERZH-it`), documents (not entities), positions (not entities) and generic institution words. See `guidelines/annotation_guidelines_v1.md`.

## Files

- `DATASHEET.md`: the full datasheet (motivation, composition, collection, labelling, uses, licence, maintenance).
- `evaluate.py`: scores any prediction file (JSONL or CoNLL) against the test set, with no dependencies: `python evaluate.py my_predictions.jsonl --types PER,ORG,LOC`.
- `data/test.conll`: one token and its BIO tag per line, a blank line between sentences.
- `data/test.jsonl`: one sentence per line with id, country, doc_type, tokens, ner_tags. The id has the form doc_code-paragraph-sentence, for example cb9dee28-0500-02.
- `data/split_documents.csv`: the document-level split. One row per document: doc_code (the first 8 characters of the MD5 hash of the original file, which is also the start of every sentence id), file (the file name as downloaded), source (the site), country, doc_type, split (test or train), sentences_in_pool, sentences_drawn_for_test and sentences_in_release (after the 2 SKIP lines were removed).
- `guidelines/annotation_guidelines_v1.md`: the full guidelines, hard cases and decision log.
- `scripts/`: corpus inventory and cleaning, document-level split, rule-based pre-annotation, consistency check, BIO export, self-agreement scoring, second-annotator sampling and scoring (`make_agreement_sample.py`, `score_agreement.py`), and document-mention counts (`count_documents.py`).
- `notebooks/albanian_ner_baselines.ipynb`: XLM-R, mDeBERTa-v3 and Glot500 fine-tuned on WikiANN-sq and scored on the test set (Colab, T4).
- `notebooks/albanian_ner_llm.ipynb`: Qwen3-8B and Qwen2.5-7B-Instruct, zero-shot and few-shot (Colab or Kaggle, T4).
- `notebooks/albanian_ner_baselines_v2.ipynb`: the encoder notebook extended with the AlbNER cross-corpus test (runs on Colab or Kaggle).
- `results/albner_crosstest/`: per-run and summary scores of the AlbNER cross-corpus test.
- `results/second_annotator/`: the 100 sentence ids of the second-annotator sample and the agreement scores.

## Main results (micro F1 on PER, ORG, LOC)

| System | WikiANN-sq test | This test set |
|---|---|---|
| mDeBERTa-v3 base (WikiANN, 3 seeds) | 0.935 | 0.630 ± 0.071 |
| XLM-RoBERTa base (WikiANN, 3 seeds) | 0.929 | 0.572 ± 0.045 |
| Glot500 base (WikiANN, 3 seeds) | 0.920 | 0.526 ± 0.017 |
| Qwen3-8B, guidelines + 8 examples (no training) | - | 0.693 |

The encoders varied a lot between seeds on this test set. For mDeBERTa-v3, the three runs scored 0.656, 0.550 and 0.684, a range of 13.5 points, against 0.4 points on WikiANN.

## Cross-corpus test with AlbNER (micro F1 on PER, ORG, LOC, mean of 3 seeds)

| Trained on | Model | WikiANN-sq test | AlbNER test | This test set |
|---|---|---|---|---|
| WikiANN-sq | mDeBERTa-v3 base | 0.933 | 0.656 | 0.600 |
| WikiANN-sq | XLM-RoBERTa base | 0.931 | 0.687 | 0.594 |
| WikiANN-sq | Glot500 base | 0.917 | 0.652 | 0.576 |
| AlbNER (500 sentences) | mDeBERTa-v3 base | 0.537 | – | 0.616 |
| AlbNER (500 sentences) | XLM-RoBERTa base | 0.591 | – | 0.639 |
| AlbNER (500 sentences) | Glot500 base | 0.409 | – | 0.323 |

The models trained on WikiANN lost 24 to 28 points already on AlbNER and only 6 to 9 more on this test set, so most of the drop comes from the annotation rather than the domain. These runs used two T4 GPUs on Kaggle, so their scores differ from the table above.

## Annotation quality

One annotator. Self-agreement on 143 sentences annotated twice, four days apart: exact span F1 0.663, word-level Cohen's kappa 0.777 (PER 1.000, LOC 0.786, ORG 0.673, MISC 0.267). Most disagreements were early decisions made before the guidelines were finalised; MISC labels should be used with care.

A second annotator, a native speaker of Albanian not involved in the project, labelled a stratified sample of 100 test sentences with the final guidelines and no pre-annotation. Agreement with the gold labels: exact span F1 0.756 (PER 1.000, ORG 0.774, LOC 0.767, MISC 0.333; PER+ORG+LOC 0.812), word-level Cohen's kappa 0.853. Details are in the thesis.

## Known issues

A second annotator labelled 100 test sentences in December 2026 (see `results/second_annotator/`). The comparison pointed to about eight possible errors in this version of the gold labels. They are listed here and will be fixed in the next version. All scores in the thesis were computed on this version, unchanged.

| Sentence id | Current label | Likely correction |
|---|---|---|
| 62f1c652-0012-01 | one LOC span over "Republikës së Shqipërisë dhe Bankës Evropiane për Rindërtim dhe Zhvillim" | LOC "Republikës së Shqipërisë" + ORG "Bankës Evropiane për Rindërtim dhe Zhvillim" |
| 2bc0a184-0026-02 | one ORG span over three sectors | one ORG span per sector |
| cb9dee28-0336-01 | MISC "Menaxhimin e Financave Publike" (inside a law title) | O |
| 2bc0a184-0338-00 | ORG "Sektorin Minerar" (inside a law title) | O |
| 09f617df-0031-01 | ORG on a name fragment without its head word | O |
| f8e74915-0213-01 | MISC span starts with the opening quotation mark | span without the quotation mark |
| 9ff61ce8-0031-00 | ORG ends before "në Fushën e Mbrojtjes" | ORG including "në Fushën e Mbrojtjes" |
| 2bc0a184-0089-02 | MISC "Rregjistri i kontratave" | O |

## Licence

- Annotations and guidelines: CC BY 4.0.
- Code: MIT.
- Source text: information published by Albanian public bodies on opendata.gov.al may be reused under Albania's standard licence for the reuse of public sector information (Law No. 33/2022), with attribution to the source. Parliamentary texts are official documents published by the parliaments of Albania, Kosovo and North Macedonia. Please cite the original sources when you reuse the text.

No personal data of private individuals is included: files with named lists of private persons were excluded during collection.

## Citation

Kelaj, M. (2026). *Named Entity Recognition for Albanian: Modeling Albania-Specific Entities in a Low-Resource Setting.* MSc thesis, University of New York Tirana.
