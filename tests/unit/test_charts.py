from app.extractors.html import extract_document


def test_chart_caption_is_addressable_and_missing_data_is_marked_partial():
    document = extract_document("https://example.org/chart", "<html><body><main><h1>Report</h1><figure class='chart'><figcaption>Quarterly revenue</figcaption><canvas aria-label='Revenue by quarter'></canvas></figure></main></body></html>")
    chart = next(item for item in document.slices if item.kind == "chart")
    assert "Quarterly revenue" in chart.content
    assert any(item["code"] == "partial" for item in document.warnings)
