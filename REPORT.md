# Báo cáo Lab Day 17 — Agent Knowledge Base

**Họ tên:** Phạm Văn Nam · **MSSV:** 2A202603681 · **Provider / model:** `LLM_PROVIDER=claude-cli`, `MODEL_STRONG=claude-sonnet-5-5`, `MODEL_FAST=claude-haiku-5-5`

## 0. Đọc repo

1. **Công bằng:** mọi hệ thống trả lời cùng 25 câu với cùng generator (`MODEL_STRONG`), nên chênh lệch chỉ đến
   từ ngữ cảnh. `run_one` reset bộ đếm trước khi chạy hệ thống và chốt số liệu trước khi gọi judge, nên chi phí
   judge không tính cho ai. Lời gọi trúng cache vẫn cộng lại token và thời gian gốc. Chi phí index wiki/graph
   ghi riêng trong `out/index_costs.json`. **Token song song:** `usage()` là `threading.local`, mỗi cặp (hệ thống,
   câu) chạy trên một thread; worker của `llm.imap/pmap` đếm riêng rồi cộng (có `_lock`) vào bộ đếm của thread
   cha đã gọi `imap`.
2. Front-matter: `url, title, section, prev, next, links, symbols`. `links` + `next` dùng ở Part 3 (tool
   `follow_links`) và Part 5 (cạnh `LINKS_TO`, `NEXT`); `symbols` sinh `MENTIONS` và `MEMBER_OF`, và làm seed cho
   GraphRAG (Part 6); `section` sinh `IN_SECTION`. `prev` không được dùng (graph chỉ có `NEXT`).
3. 25 câu: single_hop 13, multi_hop 4, cross_component 3, aggregation 2, unanswerable 2, conflict 1. Dự đoán
   flat thua ở multi_hop / cross_component / conflict (cần 2–3 trang trong một lần top-6), aggregation (liệt kê
   đủ một danh sách rải nhiều chunk) và unanswerable (dễ bịa từ chunk na ná).

## 1. Khám phá corpus

| Section | timeline-js | timeline-react | examples | features | installing | basics | best-practices | integrations | about | graph-nexus | site |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Số trang | 24 | 21 | 13 | 12 | 10 | 8 | 7 | 6 | 5 | 3 | 1 |

Dài nhất / ngắn nhất: `graph-nexus-timeline-js-api` (41,246 ký tự) / `examples-teammessages` (105) · 16 cặp gần
trùng (Jaccard shingle 5 từ ≥ 0.5; 15 cặp timeline-js ↔ timeline-react, cao nhất `handling-time` 0.98) · top
symbol: `Chart.load` (12 trang), `Chart.layout` (10), `Chart.foreground` (8).

- **Gần trùng:** 32/110 trang (29%) nằm trong cặp gần trùng. Một cặp js/react lọt top-6 chiếm 2 slot cho 1 nội
  dung, giảm số nội dung khác biệt trong ngữ cảnh; hai trang gần y hệt chỉ khác vài token nên BM25 không đủ tín
  hiệu chọn đúng biến thể.
- **Độ dài lệch 393×:** retriever xếp hạng **chunk** (heading chunk ≤ ~2000 ký tự), nên `b=0.75` chỉ so các chunk
  với nhau, không phạt cả trang 41K. Hệ quả thật của trang dài là: (1) phân mảnh: nội dung một trang rải trên
  nhiều chunk, top-6 có thể chỉ lấy được một phần; (2) chiếm sóng: một trang sinh nhiều chunk cùng chủ đề có thể
  ăn nhiều slot top-6; (3) cắt sai chỗ: `fixed_chunks` cắt theo ký tự, có thể cắt giữa code fence hay bảng.
- **Symbol rải nhiều trang:** đếm từ khoá không phân biệt trang định nghĩa với trang nhắc qua; cần thông tin
  quan hệ giữa symbol, component và trang.

Hệ quả: **8/25 câu cần nhiều trang** (multi_hop 4 + cross_component 3 + conflict 1, gold 2–3 trang) và **2/25
câu cần liệt kê đầy đủ** (aggregation q07, q21, gold chỉ 1 trang), đúng những chỗ ba đặc điểm trên gây khó.

## 2. Chunking, BM25, flat RAG

| Câu hỏi | Gold page | `fixed` top-6 có gold? | `heading` top-6 có gold? |
|---|---|---|---|
| q11 (conflict) | about-security, features-pdf-export, third-party-libraries | 2/3 (mất `features-pdf-export`) | **3/3** |
| q09 (cross_component) | basics-combos, basics-map-mode | 1/2 | 1/2 |
| q10 (cross_component) | basics-map-mode, features-3d-view | 1/2 | 1/2 |
| q18 (multi_hop) | about-deprecation-process, installing-upgrading | 1/2 | 1/2 |
| **Tổng 23 câu có gold** | | 19/23 đủ gold · micro 30/34 (88%) | **20/23 đủ gold · micro 31/34 (91%)** |

**Vì sao breadcrumb và tách `camelCase` giúp BM25?** BM25 chỉ chấm theo từ khớp. Breadcrumb đưa tên trang và
section vào text chunk, nên "PDF Export > Dependencies" vẫn chứa `pdf`, `export` dù body không nhắc lại. Tách
camelCase/dấu chấm biến `GraphNexus.webGLSupport` thành `webglsupport, web, gl, support`, nên câu hỏi văn xuôi
("WebGL support") khớp được tên API viết liền. Thí nghiệm (heading chunks, 23 câu, thứ hạng chunk gold đầu tiên):

| Biến thể | MRR | Recall top-6 | Câu đổi hạng |
|---|---|---|---|
| Đầy đủ | **0.946** | 0.935 | — |
| Bỏ breadcrumb | 0.886 | 0.935 | q10: 1 → 5, q15: 1 → 2 |
| Bỏ tách camelCase | 0.936 | 0.957 | q10: 1 → 3, nhưng q07: 2 → 1 |

Breadcrumb giúp rõ nhất (đẩy gold lên hạng 1), dù recall top-6 không đổi. Tách camelCase có lợi nhỏ và không đều:
nó cũng sinh token mảnh phổ biến gây nhiễu (q07).

## 3. Agentic loop

| Câu | Số bước | Chuỗi hành động | Dừng vì |
|---|---|---|---|
| q10 (dừng ngay bước 1) | 1 | `search(question)` → `answer` | judge cho là đủ, nhưng recall chỉ 1/2 (thiếu `basics-map-mode`) |
| (phải `follow_links`) | — | không xảy ra ở 5 câu đã chạy (q01, q09, q10, q18, q24) | judge không bao giờ báo thiếu |
| q24 (unanswerable) | 3 | `search` ×3 ("…license price per developer seat" +1 → "…pricing seat" +3 → "…purchase seats" +0) | **kẹt** (bước 3 không thêm gì), `sufficient=False`, trả lời "does not cover" (đúng) |

Ở cả 4 câu trả lời được, judge (model fast) nói "đủ" ngay bước 1 nên recall không tăng so với flat (q09, q10, q18
vẫn 1/2): ở q18, trang deprecation đủ để viết một câu trả lời trôi chảy nên judge không thấy thiếu
`installing-upgrading`. Agentic chỉ hành động khi không có câu trả lời nào trông hợp lý (q24), và khi đó dừng và
từ chối đúng. **Chi phí:** trên benchmark đầy đủ agentic dùng 2.2 lời gọi/câu so với 1.0 của flat (**+1.2**, toàn
bộ là judge tier fast), latency 11.1 s so với 5.7 s; token vào tier strong lại thấp hơn vì `tool_search` lấy 4
chunk thay vì 6, nên chi phí/câu ($0.0033) còn thấp hơn flat ($0.0038).

## 4. Compiled wiki

Build đầy đủ: 110 trang → 22 bài, 16 trang bị đánh dấu trùng, 54 dòng `CONFLICT:` trong `data/wiki/_lint.md`.
Tập 16 trang trùng **khác** tập 16 cặp ở mục 1, chỉ trùng số: `find_near_duplicates` chỉ so các trang khác
section, nên loại cặp `installing-…-react` ↔ `installing-…-vue` (cùng section `installing`; đúng, vì đó là hai
framework khác nhau chỉ chung văn khuôn); và `shingles()` bỏ dấu câu (`[a-z0-9]+`) trong khi `explore.py` dùng
`.split()`, nên trang nhiều code `timeline-react-handling-events` vượt ngưỡng 0.5 ở đây mà không vượt ở mục 1.

- Dòng `CONFLICT:` và kiểm tra trên trang gốc:
  - `export`: *"PDF export has no dependency because the PDF writer is built into Nexus … [features-pdf-export] vs
    PDF export uses PDFKit and can also use SVG-to-PDFKit [integrations-third-party-libraries]"*. **Đúng**: mục
    Dependencies của `features-pdf-export` ghi "None. The PDF writer is built into Nexus"; `third-party-libraries:25`
    và `about-security:27` nói cần PDFKit. Đây là mâu thuẫn của q11.
  - `rendering-performance`: *"the recommended default is 'auto' [about-performance] vs WebGL is Nexus' default
    rendering method [basics-architecture]"*. **Đúng**: `about-performance:34` vs `basics-architecture:34`.
  - `versions-upgrading`: "ít nhất sáu tháng báo trước" [about-deprecation-process] vs "remain available until the
    next major release" [timeline-js-alpha-beta-features]. **Căng thẳng do khác phạm vi** (chính sách chung vs
    trang Timeline JS), không phải mâu thuẫn trực diện.
  - Nhiều dòng còn lại là cùng mâu thuẫn PDF lặp ở các chủ đề khác, nên 54 dòng không phải 54 mâu thuẫn.
- Chi phí index wiki: **129 lời gọi** (107 fast + 22 strong), **209,061 / 80,860 token**, $0.63.

## 5. Knowledge graph

Graph đầy đủ: **1,104 node, 4,503 cạnh** (108 lời gọi strong, 128,459 / 55,333 token, $0.81).

| Loại node / quan hệ | Số lượng | Lớp |
|---|---|---|
| Page / Section / Symbol / Object | 110 / 11 / 266 / 11 | deterministic |
| IN_SECTION / NEXT / LINKS_TO / MENTIONS / MEMBER_OF | 110 / 95 / 347 / 434 / 256 | deterministic |
| Feature / Option / Value / Component / Method / Library / Mode / Event | 194 / 135 / 97 / 79 / 65 / 64 / 40 / 32 | llm |
| PART_OF / REQUIRES / CONFIGURED_BY / DEFAULT_IS / ALTERNATIVE_TO / IGNORES / INCOMPATIBLE_WITH / REPLACED_BY | 303 / 227 / 201 / 110 / 81 / 39 / 39 / 26 | llm (1,026 triple) |
| MENTIONED_IN / RELATED | 1,347 / 888 | derived |

- Tỉ lệ triple bị loại: sai ontology **0%**, sai evidence **0%** (0/1,026, đếm bằng cách phát lại reply đã cache).
  Model tuân thủ ontology, còn bộ kiểm tra evidence lỏng (chỉ cần 70% từ có trên trang).
- 3 triple hữu ích nhất: `view3d -[INCOMPATIBLE_WITH]-> map mode` [features-3d-view] (trả lời thẳng q10);
  `PDF export -[REQUIRES]-> PDFKit` [about-security] (một vế của mâu thuẫn q11); `rendering mode -[DEFAULT_IS]->
  auto` [about-performance] cùng `Nexus rendering -[DEFAULT_IS]-> WebGL` [integrations-webgl] (lộ mâu thuẫn renderer).
- Triple sai lọt qua: `3D view -[ALTERNATIVE_TO]-> 2D` [examples-centrality], evidence "View 2D 3D" chỉ là nhãn nút
  trong demo. `evidence_ok` kiểm tra câu trích **có tồn tại** trên trang, không kiểm tra nó **chứng minh** quan hệ.

## 6. GraphRAG

- **q11:** seed `ent:pdf export`, `ent:export`, `ent:nexus` + 3 trang BM25 (`third-party-libraries`,
  `about-security`, `basics-architecture`); subgraph 2 hop 180 node / 464 cạnh. 6 trang vào ngữ cảnh:
  `features-pdf-export`, `timeline-react-export`, `graph-nexus`, `installing-importing-graph-nexus`,
  `…-with-rollup`, `third-party-libraries`. So với flat (đủ 3 gold): graph đưa `features-pdf-export` lên đầu nhưng
  **đánh rơi `about-security`** dù đó là seed, vì passage xếp theo số fact trích dẫn. Recall 2/3, điểm 0.5.
- **Bỏ hub cut-off** (`HUB_DEGREE` = ∞) ở q11: subgraph 180 → 424 node, 464 → 1,319 cạnh, nhưng ngữ cảnh và câu trả
  lời **giống hệt** (2,506 token, điểm 0.5), vì `textualize` chỉ giữ 40 fact và 6 trang đứng đầu. Hub cut-off giữ
  bước duyệt rẻ; phần lọc thật do bước xếp hạng.

## 7. Benchmark

| system | accuracy | gold-page recall | latency (s) | LLM calls | tokens in / out | cost / q (USD) | errors |
|---|---|---|---|---|---|---|---|
| closed_book | 34% | 0% | 8.22 | 1.0 | 47 / 231 | 0.0024 | 0 |
| flat | **94%** | 93% | 5.72 | 1.0 | 1126 / 158 | 0.0038 | 0 |
| agentic | 92% | 92% | 11.14 | 2.2 | 1962 / 197 | 0.0033 | 0 |
| wiki | 88% | **98%** | 5.85 | 1.0 | 2833 / 156 | 0.0072 | 0 |
| graph | 88% | 85% | 5.84 | 1.0 | 2709 / 141 | 0.0068 | 0 |
| hybrid | 92% | **98%** | 6.07 | 1.0 | 2870 / 162 | 0.0074 | 0 |

1. **Thắng theo loại:** flat thắng single_hop / cross_component / unanswerable (100% cả ba); thêm ngữ cảnh chỉ thêm
   nhiễu: q14 graph 0 điểm vì có `timeline-react-migration` nhưng thiếu `timeline-js-migration` (trang chứa danh
   sách đầy đủ), nên trả lời "does not cover". **Wiki thắng conflict** (100% so với 50%): mâu thuẫn q11 đã được
   viết sẵn thành dòng `CONFLICT:`, còn flat có đủ 3 trang gold nhưng vẫn chọn một phe. Aggregation hoà 75% (q07
   chỉ wiki đúng hẳn, q21 wiki tụt 0.5); multi_hop hoà 88% (q18 không hệ nào lấy được `installing-upgrading`).
2. **Recall chỉ giải thích một phần:** wiki recall cao nhất (98%) mà accuracy 88%. Có 14 trường hợp recall = 1 vẫn
   < 1 điểm, ví dụ q11 flat (đủ gold, chọn một phe) và q07 flat/agentic/graph/hybrid (đủ trang, liệt kê thiếu).
   Recall đo "trang có mặt", không đo "dùng đúng/đủ"; recall của wiki còn bị thổi phồng vì một bài trích nhiều slug.
3. **Hoà vốn:** khi `chi phí index ≤ N × (cost/câu flat − cost/câu hệ đó)`. Wiki ($0.0072) và graph ($0.0068) đắt
   hơn flat ($0.0038) **mỗi câu** vì ngữ cảnh dài ~2.5×, nên hiệu số âm: **không bao giờ hoà vốn** về chi phí; index
   ($0.63, $0.81) là chi phí cộng thêm. Thứ duy nhất mua được là chất lượng ở conflict/aggregation (q07, q11).
4. **Kiểm tra tay 5 câu:** đồng ý **4/5** (q14 graph 0, q07 wiki 1, q13 agentic 0.5, q25 closed_book 0.5). Không
   đồng ý q04 wiki 0.5: câu trả lời nêu mâu thuẫn giữa `basics-combos` (grid cho combo chữ nhật) và
   `basics-layout-basics:73` ("Lens is the default layout … inside open combos"); câu đó có thật nên câu trả lời
   trung thực, judge trừ điểm chỉ vì đáp án tham chiếu không nhắc. Thiên lệch khi judge cùng model: ưu tiên văn
   phong của chính nó, và bám đáp án tham chiếu nên phạt quan sát đúng nằm ngoài đáp án.
5. **Ý nghĩa thống kê:** bootstrap ghép cặp, lấy lại 25 câu có hoàn lại 1000 lần (seed 17), phân vị 2.5–97.5% của
   hiệu accuracy. Chạy lại: `python scripts/bootstrap_ci.py`.

   | So sánh | flat − closed_book | flat − agentic | flat − hybrid | flat − wiki | flat − graph | wiki − graph |
   |---|---|---|---|---|---|---|
   | Hiệu | +60 pp | +2 pp | +2 pp | +6 pp | +6 pp | 0 pp |
   | KTC 95% | [+48, +72] | [0, +6] | [0, +6] | [−4, +16] | [0, +16] | [−10, +12] |

   Chỉ "có vs không truy xuất" là chắc chắn; mọi cặp hệ có truy xuất đều có khoảng chứa 0 (cận dưới bằng 0 khi
   flat không thua ở câu nào). Với 25 câu, chênh lệch dưới ~10–15 pp không phân biệt được với may rủi.

**Giới hạn:** 25 câu, loại hiếm chỉ 1–4 câu (conflict n=1); mỗi hệ chạy một lần (cache làm lần chạy lại y hệt,
không đo được dao động); judge chính là `claude-sonnet-5-5`; giá là bảng giá niêm yết trong `.env` (Sonnet 2/10,
Haiku 0.10/0.50 USD/1M token) nhưng lời gọi chạy qua `claude-cli`, nên chi phí là ước tính theo token.

## 8. Khuyến nghị

Với một bộ tài liệu SDK thật của công ty, tôi sẽ chọn **flat RAG với heading chunks làm mặc định, cộng một bước
compiled wiki chỉ để lint mâu thuẫn**. Flat đạt accuracy cao nhất (94%) với chi phí và độ trễ thấp nhất ($0.0038,
5.7 s), và bootstrap cho thấy các hệ phức tạp hơn không vượt nó có ý nghĩa. Agentic tốn gấp đôi độ trễ mà không
thêm recall vì judge gần như luôn dừng ở bước 1; wiki và graph đắt hơn mỗi câu và không bao giờ hoà vốn. Nhưng
wiki là hệ duy nhất đúng câu conflict, và `_lint.md` phát hiện được mâu thuẫn thật (PDF dependency, renderer mặc
định), nên tôi dùng nó như công cụ bảo trì tài liệu cho người viết docs, không phải đường trả lời chính.
