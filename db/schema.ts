import { sqliteTable, text, integer, primaryKey } from 'drizzle-orm/sqlite-core';
export const workspaces = sqliteTable('workspaces', {
  userId: text('user_id').primaryKey(),
  payload: text('payload').notNull(),
  revision: integer('revision').notNull(),
  updatedAt: text('updated_at').notNull(),
});
export const workspaceChunks = sqliteTable('workspace_chunks', {
  userId: text('user_id').notNull(),
  snapshotKey: text('snapshot_key').notNull(),
  chunkIndex: integer('chunk_index').notNull(),
  payload: text('payload').notNull(),
}, t => [primaryKey({columns:[t.userId,t.snapshotKey,t.chunkIndex]})]);
