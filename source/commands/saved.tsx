import React, {useCallback} from 'react';
import zod from 'zod';
import {option} from 'pastel';
import {
	OneTurnCommand,
	outputJson,
	jsonSuccess,
	outputText,
} from '../utils/one-turn.js';
import {type InstagramClient} from '../client.js';

export const description = 'List saved posts, and optionally download them';

export const options = zod.object({
	username: zod
		.string()
		.optional()
		.describe(
			option({
				alias: 'u',
				description: 'Account username to use',
			}),
		),
	output: zod
		.string()
		.optional()
		.describe(
			option({
				alias: 'o',
				description: 'Output format (json)',
			}),
		),
	limit: zod
		.number()
		.default(20)
		.describe(
			option({
				alias: 'l',
				description: 'Maximum number of saved posts to show',
			}),
		),
	download: zod
		.string()
		.optional()
		.describe(
			option({
				description: 'Download media from a post to this file path',
			}),
		),
	postId: zod
		.string()
		.optional()
		.describe(
			option({
				description: 'Post ID to download (use with --download)',
			}),
		),
});

type Properties = {
	readonly options: zod.infer<typeof options>;
};

export default function Saved({options}: Properties) {
	const run = useCallback(
		async (client: InstagramClient) => {
			const isJson = options.output === 'json';

			// Download mode
			if (options.download) {
				if (!options.postId) {
					throw new Error('--post-id <id> is required when using --download');
				}

				// Find the post first
				const posts = await client.getSavedPosts();
				const post = posts.find(p => p.id === options.postId);

				if (!post) {
					throw new Error(
						`Saved post ${options.postId} not found. The post may be too old or the ID may be invalid.`,
					);
				}

				// mock message to re-use existing downloadMediaFromMessage logic
				const messageMock = {
					itemType: 'media',
					media: {
						id: post.id,
						media_type: post.media_type,
						image_versions2: post.image_versions2,
						video_versions: post.video_versions,
						original_width: 0,
						original_height: 0,
					},
				} as any;

				const savedPath = await client.downloadMediaFromMessage(
					// eslint-disable-next-line @typescript-eslint/no-unsafe-argument
					messageMock,
					options.download,
				);

				if (isJson) {
					outputJson(
						jsonSuccess({
							postId: options.postId,
							path: savedPath,
							downloaded: true,
						}),
					);
				} else {
					outputText(`Media downloaded to ${savedPath}`);
				}

				return;
			}

			// Read mode: fetch and display
			const posts = await client.getSavedPosts();
			const limited = posts.slice(0, options.limit);

			if (isJson) {
				outputJson(
					jsonSuccess(
						limited.map(p => ({
							id: p.id,
							caption: p.caption?.text,
							media_type: p.media_type,
							taken_at: p.taken_at,
						})),
					),
				);
				return;
			}

			if (limited.length === 0) {
				outputText('No saved posts found.');
				return;
			}

			for (const p of limited) {
				const text = p.caption?.text
					? p.caption.text.slice(0, 50).replaceAll('\n', ' ')
					: '[No caption]';
				outputText(`[${p.id}] ${text}`);
			}
		},
		[options],
	);

	return (
		<OneTurnCommand
			username={options.username}
			output={options.output}
			run={run}
		/>
	);
}
