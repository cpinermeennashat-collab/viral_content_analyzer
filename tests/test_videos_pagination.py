from unittest.mock import MagicMock

from youtube_research.videos import fetch_video_details, index_uploads, parse_iso8601_duration, top_n_by_views


def _mock_response(json_data):
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = json_data
    return resp


def test_parse_iso8601_duration():
    assert parse_iso8601_duration("PT12M34S") == 12 * 60 + 34
    assert parse_iso8601_duration("PT1H2M3S") == 3600 + 120 + 3
    assert parse_iso8601_duration("PT45S") == 45
    assert parse_iso8601_duration("") == 0


def test_index_uploads_follows_pagination():
    page1 = {
        "items": [
            {
                "contentDetails": {"videoId": "a1"},
                "snippet": {"title": "Video A", "description": "", "publishedAt": "2023-01-01T00:00:00Z", "thumbnails": {}},
            }
        ],
        "nextPageToken": "TOKEN2",
    }
    page2 = {
        "items": [
            {
                "contentDetails": {"videoId": "a2"},
                "snippet": {"title": "Video B", "description": "", "publishedAt": "2023-01-02T00:00:00Z", "thumbnails": {}},
            }
        ],
        # no nextPageToken -> last page
    }

    session = MagicMock()
    session.get.side_effect = [_mock_response(page1), _mock_response(page2)]

    stubs = index_uploads("UPLOADS_PLAYLIST_ID", api_key="fake", session=session)

    assert [s.video_id for s in stubs] == ["a1", "a2"]
    assert session.get.call_count == 2
    # second call must carry the pageToken from the first response
    second_call_params = session.get.call_args_list[1].kwargs["params"]
    assert second_call_params["pageToken"] == "TOKEN2"


def test_index_uploads_respects_max_videos():
    page1 = {
        "items": [
            {"contentDetails": {"videoId": "a1"}, "snippet": {"title": "A", "description": "", "publishedAt": None, "thumbnails": {}}},
            {"contentDetails": {"videoId": "a2"}, "snippet": {"title": "B", "description": "", "publishedAt": None, "thumbnails": {}}},
        ],
        "nextPageToken": "TOKEN2",
    }
    session = MagicMock()
    session.get.side_effect = [_mock_response(page1)]

    stubs = index_uploads("PLAYLIST", api_key="fake", session=session, max_videos=1)

    assert [s.video_id for s in stubs] == ["a1"]
    assert session.get.call_count == 1  # stopped before requesting page 2


def test_fetch_video_details_batches_in_groups_of_50():
    video_ids = [f"v{i}" for i in range(75)]

    def make_batch_response(ids):
        return _mock_response(
            {
                "items": [
                    {
                        "id": vid,
                        "snippet": {"title": vid, "description": "", "publishedAt": None, "thumbnails": {}},
                        "statistics": {"viewCount": "100", "likeCount": "10", "commentCount": "1"},
                        "contentDetails": {"duration": "PT1M"},
                    }
                    for vid in ids
                ]
            }
        )

    session = MagicMock()
    session.get.side_effect = [
        make_batch_response(video_ids[:50]),
        make_batch_response(video_ids[50:]),
    ]

    details = fetch_video_details(video_ids, api_key="fake", session=session)

    assert session.get.call_count == 2
    assert len(details) == 75
    assert details[0].view_count == 100
    assert details[0].duration_seconds == 60


def test_top_n_by_views_sorts_descending():
    from youtube_research.videos import VideoDetail

    videos = [
        VideoDetail("a", "A", "", None, None, 60, 500, None, None),
        VideoDetail("b", "B", "", None, None, 60, 5000, None, None),
        VideoDetail("c", "C", "", None, None, 60, 2000, None, None),
    ]
    top = top_n_by_views(videos, n=2)
    assert [v.video_id for v in top] == ["b", "c"]
