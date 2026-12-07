CREATE TABLE `workspace_chunks` (
	`user_id` text NOT NULL,
	`snapshot_key` text NOT NULL,
	`chunk_index` integer NOT NULL,
	`payload` text NOT NULL,
	PRIMARY KEY(`user_id`, `snapshot_key`, `chunk_index`)
);
