from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0001_create_tables'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        'posts',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('platform', sa.String(length=50), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('author', sa.String(length=200), nullable=True),
        sa.Column('timestamp', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column('url', sa.String(length=1000), nullable=True),
    )
    op.create_table(
        'rumor_clusters',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('topic', sa.String(length=300), nullable=False),
        sa.Column('related_post_ids', sa.JSON(), nullable=False),
        sa.Column('embedding_vector', sa.JSON(), nullable=False),
    )
    op.create_table(
        'verifications',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('post_id', sa.Integer(), sa.ForeignKey('posts.id'), nullable=False),
        sa.Column('label', sa.String(length=50), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('sources', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        'alerts',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('verification_id', sa.Integer(), sa.ForeignKey('verifications.id'), nullable=False),
        sa.Column('recipients', sa.JSON(), nullable=False),
        sa.Column('sent_time', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False),
    )
    op.create_table(
        'admins',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('username', sa.String(length=100), nullable=False, unique=True),
        sa.Column('hashed_password', sa.String(length=200), nullable=False),
    )

def downgrade():
    op.drop_table('admins')
    op.drop_table('alerts')
    op.drop_table('verifications')
    op.drop_table('rumor_clusters')
    op.drop_table('posts')
