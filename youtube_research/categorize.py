"""Topic categorization that generalizes to any channel, not just one niche.

Two layers, combined:
  1. Format tags -- generic rule-based labels (How-To, Ranking/List, Origin
     Story, Rivalry/Comparison, News/Reaction, Interview/Q&A, Review) that
     apply across YouTube regardless of subject matter.
  2. Topic clusters -- unsupervised TF-IDF + KMeans over titles/descriptions,
     auto-labeled from each cluster's top terms. This is what actually adapts
     to *this* channel's subject matter instead of assuming a fixed taxonomy.

If scikit-learn isn't installed, clustering is skipped and only format tags
are produced -- the pipeline still runs, just with a thinner topic signal.
"""

from __future__ import annotations

from dataclasses import dataclass, field

try:
    from sklearn.cluster import KMeans
    from sklearn.feature_extraction.text import TfidfVectorizer

    _HAS_SKLEARN = True
except ImportError:  # pragma: no cover - exercised only when sklearn is absent
    _HAS_SKLEARN = False

FORMAT_RULES: dict[str, list[str]] = {
    "How-To / Explainer": ["how to", "how does", "why does", "explained", "guide"],
    "Ranking / List": ["top 10", "top 5", "best ", "worst ", "ranked", "ranking"],
    "Origin / Rise & Fall Story": [
        "rise and fall", "rise & fall", "how i built", "how he built", "how she built",
        "origin", "story of", "empire", "collapse",
    ],
    "Rivalry / Comparison": [" vs ", " versus ", "accidentally created", "destroyed"],
    "News / Reaction": ["breaking", "reacts to", "reaction", "just happened", "update"],
    "Interview / Q&A": ["interview", "q&a", "ask me anything", "ama", "answers your"],
    "Review": ["review", "unboxing", "first impressions", "tested"],
}


@dataclass
class CategoryResult:
    video_id: str
    format_tags: list[str] = field(default_factory=list)
    cluster_id: int | None = None
    cluster_label: str = "Uncategorized"


def _format_tags(title: str, description: str) -> list[str]:
    text = f"{title} {description}".lower()
    tags = [label for label, keywords in FORMAT_RULES.items() if any(k in text for k in keywords)]
    return tags


def _choose_n_clusters(n_videos: int, requested: int | None) -> int:
    if requested:
        return max(2, min(requested, n_videos))
    return max(2, min(8, n_videos // 8 or 1))


def categorize_videos(
    videos: list, n_clusters: int | None = None
) -> dict[str, CategoryResult]:
    """videos: objects with .video_id, .title, .description attributes."""
    results = {
        v.video_id: CategoryResult(video_id=v.video_id, format_tags=_format_tags(v.title, v.description))
        for v in videos
    }

    if not _HAS_SKLEARN or len(videos) < 4:
        return results

    corpus = [f"{v.title} {v.title} {v.description}" for v in videos]  # upweight title
    vectorizer = TfidfVectorizer(
        max_features=2000, stop_words="english", ngram_range=(1, 2), min_df=1
    )
    matrix = vectorizer.fit_transform(corpus)

    k = _choose_n_clusters(len(videos), n_clusters)
    kmeans = KMeans(n_clusters=k, n_init=10, random_state=42)
    labels = kmeans.fit_predict(matrix)

    terms = vectorizer.get_feature_names_out()
    for cluster_id in range(k):
        centroid = kmeans.cluster_centers_[cluster_id]
        top_term_idx = centroid.argsort()[::-1][:3]
        label_terms = [terms[i] for i in top_term_idx if centroid[i] > 0]
        cluster_label = " / ".join(t.title() for t in label_terms) or f"Cluster {cluster_id}"
        for video, cluster in zip(videos, labels):
            if cluster == cluster_id:
                results[video.video_id].cluster_id = int(cluster_id)
                results[video.video_id].cluster_label = cluster_label

    return results


def category_breakdown(
    videos: list, categories: dict[str, CategoryResult]
) -> list[dict]:
    """Aggregate per-cluster-label stats (count, avg/total views) for the report."""
    by_label: dict[str, list] = {}
    for v in videos:
        label = categories[v.video_id].cluster_label
        by_label.setdefault(label, []).append(v)

    breakdown = []
    for label, vids in by_label.items():
        total_views = sum(v.view_count for v in vids)
        breakdown.append(
            {
                "label": label,
                "video_count": len(vids),
                "total_views": total_views,
                "avg_views": round(total_views / len(vids), 0) if vids else 0,
            }
        )
    breakdown.sort(key=lambda r: r["avg_views"], reverse=True)
    return breakdown
