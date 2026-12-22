# T12 · Returned items and refund

[Full answer](../tests.md) · [Raw trace](../t12_evidence.json) · [HTML view](../T12_evidence.html)

The scoped query for C-111 read nine line records. The latest order FC-24236 contains a coffee table, two lamps and a final-sale rug. The remaining six records belong to older orders and were excluded from the calculation. The return estimate is $449 + $178 − $67.35 − $79 = **$480.65**.

## Authorized PostgreSQL rows

![Latest order and all three lines](orders-1.png)

![Earlier orders, rows 4 through 6](orders-2.png)

![Earlier orders, rows 7 through 9](orders-3.png)

## Chroma results in retrieval order

The following include all candidates, even those not used in the final response. Scores are similarities, not confidence estimates.

![Policy results 1 through 3](policy-1.png)

![Policy results 4 through 6](policy-2.png)

![Policy results 7 through 9](policy-3.png)
