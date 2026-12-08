from sqlalchemy import select

from model.analysis import ResearchAnalysis


class AnalysisRepository:
    def __init__(self, db):
        self.db = db

    def save(self, topic, result, sources, provider):
        analysis = ResearchAnalysis(
            topic=topic,
            result=result,
            sources=sources,
            provider=provider,
        )
        self.db.add(analysis)
        self.db.commit()
        self.db.refresh(analysis)
        return analysis

    def find(self, analysis_id):
        return self.db.get(ResearchAnalysis, analysis_id)

    def latest(self, limit=20):
        return self.db.scalars(
            select(ResearchAnalysis).order_by(ResearchAnalysis.id.desc()).limit(limit)
        ).all()

    def delete_by_paper(self, paper_id):
        rows = self.db.scalars(select(ResearchAnalysis)).all()
        for row in rows:
            sources = row.sources or []
            if any(isinstance(item, dict) and item.get("paper_id") == paper_id for item in sources):
                self.db.delete(row)
