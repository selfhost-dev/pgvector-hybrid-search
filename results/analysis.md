# Analysis (run date 2026-12-19, RRF k=60, 40 candidates)

The examples below are the largest differences in this run, not typical queries.

## 5 Hybrid B (BM25 + vector, RRF) vs vector
Better on 84 queries, worse on 30, same nDCG@10 on 186 (of 300).

### 3 largest wins

nDCG@10 difference: +1.000
**Question 294:** Crossover hot spots are not found within gene promoters in Saccharomyces cerevisiae.
Correct answer: 10874408: Mapping Meiotic Single-Strand DNA Reveals a New Landscape of DNA Double-Strand B
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Modulation of cellular and viral promoters by muta | Expression of circadian genes correlates with live | The first gene of the Bacillus subtilis clpC opero
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 0.631, correct at rank 2 (- = not in top 10); top 3: Crossover and noncrossover pathways in mouse meios | [correct] Mapping Meiotic Single-Strand DNA Reveals a New La | Methylation of histone H3 lysine-79 by Dot1p plays
- 3 Vector (pgvector HNSW): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: A comprehensive genomic binding map of gene and ch | Histones are incorporated in trans during reassemb | Using the yeast gene deletion collection to custom
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Biophysical Constraints Arising from Compositional | Variant Histone H2A.Z Is Globally Localized to the | A comprehensive genomic binding map of gene and ch
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Mapping Meiotic Single-Strand DNA Reveals a New La | Methylation of histone H3 lysine-79 by Dot1p plays | Histone acetylation and deacetylation in yeast

nDCG@10 difference: +0.685
**Question 742:** Macrolides have no protective effect against myocardial infarction.
Correct answer: 32159283: Antibiotics and risk of subsequent first-time acute myocardial infarction.
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.631, correct at rank 2 (- = not in top 10); top 3: Placebo-Controlled Trials and Active-Control Trial | [correct] Antibiotics and risk of subsequent first-time acut | Diagnostic accuracy of single baseline measurement
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Antibiotics and risk of subsequent first-time acut | How much alcohol and how often? Population based c | Diagnostic accuracy of single baseline measurement
- 3 Vector (pgvector HNSW): nDCG@10 0.315, correct at rank 8 (- = not in top 10); top 3: Markers of myocardial damage and inflammation in r | Caveolin-1 deletion exacerbates cardiac interstiti | Macrophages in the Pathogenesis of Atherosclerosis
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Antibiotics and risk of subsequent first-time acut | Effects of Abciximab on the architecture of platel | Greater clinical benefit of more intensive oral an
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Antibiotics and risk of subsequent first-time acut | Interleukin-33 prevents apoptosis and improves sur | Effects of Abciximab on the architecture of platel

nDCG@10 difference: +0.631
**Question 660:** Ivermectin is used to treat onchocerciasis.
Correct answer: 1215116: “Rapid-Impact Interventions”: How a Policy of Integrated Control for Africa's Ne
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Association of Intracerebral Hemorrhage Among Pati | ADHD medications and risk of serious cardiovascula | Inappropriate inhaler use: assessment of use and p
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] “Rapid-Impact Interventions”: How a Policy of Inte | Arylsulfatase B Improves Locomotor Function after  | How reliable are light traps in estimating biting 
- 3 Vector (pgvector HNSW): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Interferons: Success in anti-viral immunotherapy. | Intravaginal ring eluting tenofovir disoproxil fum | Chimeric live, attenuated vaccine against Japanese
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Use of macrolides in mother and child and risk of  | Phenylpropanolamine and the risk of hemorrhagic st | Association of Intracerebral Hemorrhage Among Pati
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 0.631, correct at rank 2 (- = not in top 10); top 3: Comparative Safety of Targeted Therapies for Metas | [correct] “Rapid-Impact Interventions”: How a Policy of Inte | Interferons: Success in anti-viral immunotherapy.

### 3 largest losses

nDCG@10 difference: -0.667
**Question 1088:** Silencing of Bcl2 is important for the maintenance and progression of tumors.
Correct answer: 37549932: Antiapoptotic BCL-2 is required for maintenance of a model leukemia.
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: IL-17 promotes tumor development through the induc | Molecular mechanisms underlying tumor dormancy. | Role of tumor associated macrophages in tumor angi
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Suppression of intestinal neoplasia by deletion of | DNMT1 Inhibition Reprograms Pancreatic Cancer Stem | Prostaglandin E2 promotes intestinal tumor growth 
- 3 Vector (pgvector HNSW): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Antiapoptotic BCL-2 is required for maintenance of | BH1 and BH2 domains of Bcl-2 are required for inhi | Hematopoietic stem cells and other hematopoietic c
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 0.387, correct at rank 5 (- = not in top 10); top 3: Bcl2 Regulation by the Melanocyte Master Regulator | BCL9 promotes tumor progression by conferring enha | Cancer-Associated Fibroblasts Neutralize the Anti-
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 0.333, correct at rank 7 (- = not in top 10); top 3: Bcl2 Regulation by the Melanocyte Master Regulator | BCL9 promotes tumor progression by conferring enha | The cancer stem cell hypothesis: a guide to potent

nDCG@10 difference: -0.613
**Question 54:** AMP-activated protein kinase (AMPK) activation increases inflammation-related fibrosis in the lungs.
Correct answer: 49556906: Metformin reverses established lung fibrosis in a bleomycin model
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.333, correct at rank 7 (- = not in top 10); top 3: Screening for Lung Cancer: U.S. Preventive Service | Phosphorylation of Janus kinase 1 (JAK1) by AMP-ac | Role of AMP-activated protein kinase in mechanism 
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Treatment of nonalcoholic fatty liver disease: rol | AMP-Activated Protein Kinase: An Ubiquitous Signal | Role of AMP-activated protein kinase in mechanism 
- 3 Vector (pgvector HNSW): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Metformin reverses established lung fibrosis in a  | Phosphorylation of Janus kinase 1 (JAK1) by AMP-ac | AMP-Activated Protein Kinase: An Ubiquitous Signal
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 0.631, correct at rank 2 (- = not in top 10); top 3: Phosphorylation of Janus kinase 1 (JAK1) by AMP-ac | [correct] Metformin reverses established lung fibrosis in a  | Activation of AMP-activated protein kinase suppres
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 0.387, correct at rank 5 (- = not in top 10); top 3: AMP-Activated Protein Kinase: An Ubiquitous Signal | Phosphorylation of Janus kinase 1 (JAK1) by AMP-ac | Treatment of nonalcoholic fatty liver disease: rol

nDCG@10 difference: -0.431
**Question 535:** Hypertension is frequently observed in type 1 diabetes patients.
Correct answer: 39368721: Glucose tolerance and blood pressure: long term follow up in middle aged men.
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Hypoglycemic episodes and risk of dementia in olde | Prevention of Type 2 Diabetes Mellitus Through Inh | Shared and distinct genetic variants in type 1 dia
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Prevention of Type 2 Diabetes Mellitus Through Inh | Microvascular and Macrovascular Complications of D | Hypoglycemic episodes and risk of dementia in olde
- 3 Vector (pgvector HNSW): nDCG@10 0.431, correct at rank 4 (- = not in top 10); top 3: Etiology of type 1 diabetes. | Prevention of Type 2 Diabetes Mellitus Through Inh | Biomarkers of endothelial dysfunction and risk of 
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Prevention of Type 2 Diabetes Mellitus Through Inh | Microvascular and Macrovascular Complications of D | Impaired Awareness of Hypoglycemia in a Population
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Prevention of Type 2 Diabetes Mellitus Through Inh | Microvascular and Macrovascular Complications of D | Aliskiren combined with losartan in type 2 diabete

## 4 Hybrid A (built-in + vector, RRF) vs vector
Better on 50 queries, worse on 90, same nDCG@10 on 160 (of 300).

### 3 largest wins

nDCG@10 difference: +1.000
**Question 644:** Insulin increases risk of severe kidney failure.
Correct answer: 13619127: Diabetes treatments and risk of amputation, blindness, severe kidney failure, hy
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.631, correct at rank 2 (- = not in top 10); top 3: Global, regional, and national comparative risk as | [correct] Diabetes treatments and risk of amputation, blindn | Screening for Lung Cancer: U.S. Preventive Service
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Diabetes treatments and risk of amputation, blindn | Impaired awareness of hypoglycaemia: a review. | Mechanisms linking obesity to insulin resistance a
- 3 Vector (pgvector HNSW): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Mechanisms of progression and regression of renal  | Insulin action and resistance in obesity and type  | Metabolic syndrome as a risk factor for diabetes.
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Diabetes treatments and risk of amputation, blindn | Prevention of Type 2 Diabetes Mellitus Through Inh | Neuronal Sirt1 deficiency increases insulin sensit
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 0.387, correct at rank 5 (- = not in top 10); top 3: Metabolic syndrome as a risk factor for diabetes. | Mechanisms linking obesity to insulin resistance a | QT and QTc dispersion are accurate predictors of c

nDCG@10 difference: +1.000
**Question 587:** In transgenic mice harboring green florescent protein under the control of the Sox2 promoter, less than ten percent of the cells with green florescent colocalize with cell proliferation markers.
Correct answer: 16999023: Cell Stem Cell Article In Vivo Fate Analysis Reveals the Multipotent and Self-Re
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.333, correct at rank 7 (- = not in top 10); top 3: Placebo-Controlled Trials and Active-Control Trial | Identification of secreted proteins that mediate c | Oncofetal long noncoding RNA PVT1 promotes prolife
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 0.387, correct at rank 5 (- = not in top 10); top 3: Visualization of cell cycle in mouse embryos with  | Expression of green fluorescent protein in the ure | A promoter derived from taro bacilliform badnaviru
- 3 Vector (pgvector HNSW): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Visualization of cell cycle in mouse embryos with  | Neurons derived from reprogrammed fibroblasts func | Direct reprogramming of mouse fibroblasts to neura
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Cell Stem Cell Article In Vivo Fate Analysis Revea | Identification and characterization of subpopulati | Placebo-Controlled Trials and Active-Control Trial
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 0.431, correct at rank 4 (- = not in top 10); top 3: Visualization of cell cycle in mouse embryos with  | Neural crest-derived stem cells migrate and differ | Expression of green fluorescent protein in the ure

nDCG@10 difference: +0.685
**Question 742:** Macrolides have no protective effect against myocardial infarction.
Correct answer: 32159283: Antibiotics and risk of subsequent first-time acute myocardial infarction.
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.631, correct at rank 2 (- = not in top 10); top 3: Placebo-Controlled Trials and Active-Control Trial | [correct] Antibiotics and risk of subsequent first-time acut | Diagnostic accuracy of single baseline measurement
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Antibiotics and risk of subsequent first-time acut | How much alcohol and how often? Population based c | Diagnostic accuracy of single baseline measurement
- 3 Vector (pgvector HNSW): nDCG@10 0.315, correct at rank 8 (- = not in top 10); top 3: Markers of myocardial damage and inflammation in r | Caveolin-1 deletion exacerbates cardiac interstiti | Macrophages in the Pathogenesis of Atherosclerosis
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Antibiotics and risk of subsequent first-time acut | Effects of Abciximab on the architecture of platel | Greater clinical benefit of more intensive oral an
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Antibiotics and risk of subsequent first-time acut | Interleukin-33 prevents apoptosis and improves sur | Effects of Abciximab on the architecture of platel

### 3 largest losses

nDCG@10 difference: -1.000
**Question 51:** ALDH1 expression is associated with better breast cancer outcomes.
Correct answer: 45638119: ALDH1 is a marker of normal and malignant human mammary stem cells and a predict
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Independent Association of Lobular Involution and  | Screening for Lung Cancer: U.S. Preventive Service | Global cancer statistics 2018: GLOBOCAN estimates 
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] ALDH1 is a marker of normal and malignant human ma | PD-L1 expression in human cancers and its associat | Association between CYP2D6 polymorphisms and outco
- 3 Vector (pgvector HNSW): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] ALDH1 is a marker of normal and malignant human ma | Regulation of the expression of alkaline phosphata | Autocrine WNT signaling contributes to breast canc
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Autocrine WNT signaling contributes to breast canc | Independent Association of Lobular Involution and  | Association of type and location of BRCA1 and BRCA
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] ALDH1 is a marker of normal and malignant human ma | Profiling of residual breast cancers after neoadju | Clinical and pathologic characteristics of patient

nDCG@10 difference: -1.000
**Question 53:** ALDH1 expression is associated with poorer prognosis in breast cancer.
Correct answer: 45638119: ALDH1 is a marker of normal and malignant human mammary stem cells and a predict
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Independent Association of Lobular Involution and  | Screening for Lung Cancer: U.S. Preventive Service | Global cancer statistics 2018: GLOBOCAN estimates 
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] ALDH1 is a marker of normal and malignant human ma | Breast cancer and obesity: an update. | Profiling of residual breast cancers after neoadju
- 3 Vector (pgvector HNSW): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] ALDH1 is a marker of normal and malignant human ma | Regulation of the expression of alkaline phosphata | Autocrine WNT signaling contributes to breast canc
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Oxidative stress in cancer associated fibroblasts  | Macrophages induce COX-2 expression in breast canc | Autocrine WNT signaling contributes to breast canc
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] ALDH1 is a marker of normal and malignant human ma | Profiling of residual breast cancers after neoadju | Deleted in liver cancer-1 (DLC-1): a tumor suppres

nDCG@10 difference: -0.711
**Question 1292:** There is no association between HNF4A mutations and diabetes risks.
Correct answer: 56893404: Macrosomia and Hyperinsulinaemic Hypoglycaemia in Patients with Heterozygous Mut
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Global, regional, and national comparative risk as | Aggregation of vascular risk factors and risk of i | Association of type and location of BRCA1 and BRCA
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Macrosomia and Hyperinsulinaemic Hypoglycaemia in  | Alternative Markers of Hyperglycemia and Risk of D | Diabetes, metabolic syndrome, and breast cancer: a
- 3 Vector (pgvector HNSW): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Macrosomia and Hyperinsulinaemic Hypoglycaemia in  | Etiology of type 1 diabetes. | Shared and distinct genetic variants in type 1 dia
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 0.289, correct at rank 10 (- = not in top 10); top 3: Shared and distinct genetic variants in type 1 dia | Diabetes treatments and risk of amputation, blindn | Alternative Markers of Hyperglycemia and Risk of D
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Macrosomia and Hyperinsulinaemic Hypoglycaemia in  | Diabetes, metabolic syndrome, and breast cancer: a | Genetic and epigenetic mutations affect the DNA bi

## Exact-term questions: keyword vs vector

| Question id | Question | ts nDCG | BM25 nDCG | vector nDCG | correct rank ts / BM25 / vector |
|---|---|---|---|---|---|
| 1137 | TNFAIP3 is a tumor suppressor in glioblastoma. | 0.000 | 1.000 | 1.000 | - / 1 / 1 |
| 1163 | The DdrB protein from Deinococcus radiodurans is an alternative SSB. | 0.500 | 1.000 | 1.000 | 3 / 1 / 1 |
| 1204 | The combination of H3K4me3 and H3K79me2 is found in quiescent hair follicle stem cells. | 0.000 | 1.000 | 1.000 | - / 1 / 1 |
| 1216 | The extracellular domain of TMEM27 is cleaved in human beta cells. | 0.500 | 1.000 | 1.000 | 3 / 1 / 1 |
| 1225 | The locus rs647161 is associated with colorectal carcinoma. | 0.000 | 1.000 | 1.000 | - / 1 / 1 |

Mean nDCG@10 over these 5 questions: ts 0.200, BM25 1.000, vector 1.000

**Question 1137:** TNFAIP3 is a tumor suppressor in glioblastoma.
Correct answer: 33370: Targeting A20 Decreases Glioma Stem Cell Survival and Tumor Growth
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: IL-17 promotes tumor development through the induc | Molecular mechanisms underlying tumor dormancy. | Role of tumor associated macrophages in tumor angi
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Targeting A20 Decreases Glioma Stem Cell Survival  | Identification of p18 INK4c as a tumor suppressor  | Development of a novel mouse glioma model using le
- 3 Vector (pgvector HNSW): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Targeting A20 Decreases Glioma Stem Cell Survival  | Identification of p18 INK4c as a tumor suppressor  | EphA3 maintains tumorigenicity and is a therapeuti
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Targeting A20 Decreases Glioma Stem Cell Survival  | Identification of p18 INK4c as a tumor suppressor  | Hedgehog signaling regulates brain tumor-initiatin
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Targeting A20 Decreases Glioma Stem Cell Survival  | Identification of p18 INK4c as a tumor suppressor  | EphA3 maintains tumorigenicity and is a therapeuti

**Question 1163:** The DdrB protein from Deinococcus radiodurans is an alternative SSB.
Correct answer: 15305881: The structure of DdrB from Deinococcus: a new fold for single-stranded DNA bindi
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.500, correct at rank 3 (- = not in top 10); top 3: Estimates of animal and plant protein intake in US | Epstein-Barr virus and virus human protein interac | [correct] The structure of DdrB from Deinococcus: a new fold
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] The structure of DdrB from Deinococcus: a new fold | Role of the Single-Stranded DNA–Binding Protein Ss | Specific and cooperative binding of E. coli single
- 3 Vector (pgvector HNSW): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] The structure of DdrB from Deinococcus: a new fold | Expression and purification of recombinant methyla | Role of the Single-Stranded DNA–Binding Protein Ss
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] The structure of DdrB from Deinococcus: a new fold | Interaction of an adenovirus E3 14.7-kilodalton pr | Three-dimensional structure of the AAH26994.1 prot
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] The structure of DdrB from Deinococcus: a new fold | Role of the Single-Stranded DNA–Binding Protein Ss | Specific and cooperative binding of E. coli single

**Question 1204:** The combination of H3K4me3 and H3K79me2 is found in quiescent hair follicle stem cells.
Correct answer: 31141365: Genome-wide maps of histone modifications unwind in vivo chromatin states of the
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Very small embryonic-like stem cells with maximum  | Differentiation of mesenchymal stem cells and embr | Niche-Independent Symmetrical Self-Renewal of a Ma
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Genome-wide maps of histone modifications unwind i | Assaying proliferation and differentiation capacit | Hematopoietic stem cell quiescence promotes error-
- 3 Vector (pgvector HNSW): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Genome-wide maps of histone modifications unwind i | Chromatin signatures of pluripotent cell lines. | The polycomb group protein Suz12 is required for e
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 0.387, correct at rank 5 (- = not in top 10); top 3: Derivation of novel human ground state naive pluri | Identification and characterization of subpopulati | The abbreviated pluripotent cell cycle.
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Genome-wide maps of histone modifications unwind i | Assaying proliferation and differentiation capacit | KDM5B regulates embryonic stem cell self-renewal a

**Question 1216:** The extracellular domain of TMEM27 is cleaved in human beta cells.
Correct answer: 24142891: Tmem27: a cleaved and shed plasma membrane protein that stimulates pancreatic be
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.500, correct at rank 3 (- = not in top 10); top 3: A simple two-step protocol for the purification of | Mechanisms of pancreatic beta-cell death in type 1 | [correct] Tmem27: a cleaved and shed plasma membrane protein
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Tmem27: a cleaved and shed plasma membrane protein | ADAM13 disintegrin and cysteine-rich domains bind  | Use of synthetic peptides to locate novel integrin
- 3 Vector (pgvector HNSW): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Tmem27: a cleaved and shed plasma membrane protein | CD28 Costimulation: From Mechanism to Therapy. | Basic residues in the T-cell receptor ζ cytoplasmi
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Tmem27: a cleaved and shed plasma membrane protein | Germinal center T follicular helper cell IL-4 prod | A simple two-step protocol for the purification of
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Tmem27: a cleaved and shed plasma membrane protein | CD28 Costimulation: From Mechanism to Therapy. | ADAM13 disintegrin and cysteine-rich domains bind 

**Question 1225:** The locus rs647161 is associated with colorectal carcinoma.
Correct answer: 9650982: Genome-wide association analyses in East Asians identify new susceptibility loci
- 1 Keyword, built-in (ts_rank_cd): nDCG@10 0.000, correct at rank - (- = not in top 10); top 3: Association of aspirin and NSAID use with risk of  | Rare Variants Create Synthetic Genome-Wide Associa | ARID1A mutations in endometriosis-associated ovari
- 2 Keyword, BM25 (pg_textsearch): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Genome-wide association analyses in East Asians id | 15-Hydroxyprostaglandin dehydrogenase is down-regu | hClock gene expression in human colorectal carcino
- 3 Vector (pgvector HNSW): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Genome-wide association analyses in East Asians id | Prostaglandin E2 promotes intestinal tumor growth  | Colorectal Cancers from Distinct Ancestral Populat
- 4 Hybrid A (built-in + vector, RRF): nDCG@10 0.387, correct at rank 5 (- = not in top 10); top 3: Lack of Absent in Melanoma 2 (AIM2) expression in  | Association of aspirin and NSAID use with risk of  | ARID1A mutations in endometriosis-associated ovari
- 5 Hybrid B (BM25 + vector, RRF): nDCG@10 1.000, correct at rank 1 (- = not in top 10); top 3: [correct] Genome-wide association analyses in East Asians id | Lack of Absent in Melanoma 2 (AIM2) expression in  | Mutated KRAS results in overexpression of DUSP4, a
