from sqlalchemy import delete, func, select

from model.paper import Paper, PaperChunk


class PaperRepository:
    def __init__(self, db):
        self.db = db

    def add(self, paper):
        self.db.add(paper)
        self.db.commit()
        self.db.refresh(paper)
        return paper

    def save(self, paper):
        self.db.commit()
        self.db.refresh(paper)
        return paper

    def find_all(self):
        return self.db.scalars(select(Paper).order_by(Paper.id.desc())).all()

    def find(self, paper_id):
        return self.db.get(Paper, paper_id)

    def add_chunk(self, chunk):
        self.db.add(chunk)
        self.db.commit()
        return chunk

    def chunks(self, paper_id):
        return self.db.scalars(
            select(PaperChunk)
            .where(PaperChunk.paper_id == paper_id)
            .order_by(PaperChunk.page, PaperChunk.id)
        ).all()

    def counts(self):
        rows = self.db.execute(
            select(PaperChunk.paper_id, PaperChunk.kind, func.count())
            .group_by(PaperChunk.paper_id, PaperChunk.kind)
        ).all()
        grouped = {}
        for paper_id, kind, count in rows:
            grouped.setdefault(paper_id, {})[kind] = count
        return grouped

    def search(self, vector, limit, provider, kind=None, language=None):
        distance = PaperChunk.embedding.cosine_distance(vector)
        query = (
            select(PaperChunk, distance.label("distance"))
            .where(PaperChunk.provider == provider)
            .where(PaperChunk.embedding.is_not(None))
            .order_by(distance)
            .limit(limit)
        )
        if kind:
            query = query.where(PaperChunk.kind == kind)
        if language:
            query = query.where(PaperChunk.language == language)
        return self.db.execute(query).all()

    def delete(self, paper):
        self.db.execute(delete(PaperChunk).where(PaperChunk.paper_id == paper.id))
        self.db.delete(paper)
        self.db.commit()
