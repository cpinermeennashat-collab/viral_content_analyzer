from youtube_research.thumbnails import analyze_thumbnail, synthesize_thumbnail_bytes


def test_synthesize_and_analyze_roundtrip():
    image_bytes = synthesize_thumbnail_bytes((220, 60, 40), has_face=True)
    analysis = analyze_thumbnail("v1", image_bytes)

    assert analysis.width > 0 and analysis.height > 0
    assert 0 <= analysis.brightness <= 255
    assert 0 <= analysis.saturation <= 255
    assert len(analysis.dominant_colors) > 0
    assert 0 <= analysis.visual_hook_score <= 100


def test_warm_color_detected():
    warm_bytes = synthesize_thumbnail_bytes((230, 60, 20), has_face=False)
    cool_bytes = synthesize_thumbnail_bytes((20, 60, 230), has_face=False)

    warm = analyze_thumbnail("warm", warm_bytes)
    cool = analyze_thumbnail("cool", cool_bytes)

    assert warm.warm_ratio > cool.warm_ratio
