import gradio as gr
import subprocess
import json
import os
import tempfile

def fetch_saved_posts():
    try:
        result = subprocess.run(
            ['npx', 'instagram-cli', 'saved', '-o', 'json'],
            capture_output=True,
            text=True,
            check=True
        )
        data = json.loads(result.stdout)
        if not data.get('ok'):
            return f"Error: {data.get('error', 'Unknown error')}", []

        posts = data.get('data', [])
        formatted_posts = []
        for p in posts:
            caption = p.get('caption', '[No caption]')
            if caption:
                caption = caption[:100] + '...' if len(caption) > 100 else caption
            formatted_posts.append([p['id'], caption])

        return f"Successfully fetched {len(posts)} posts.", formatted_posts
    except subprocess.CalledProcessError as e:
        return f"CLI Error: {e.stderr}", []
    except Exception as e:
        return f"Error: {str(e)}", []

def download_video(post_id):
    if not post_id:
        return "Please select a post ID."

    try:
        # Create a temporary file to store the downloaded media
        # The CLI's downloadMediaFromMessage will automatically append the extension
        # if the path doesn't have one.
        temp_dir = tempfile.gettempdir()
        download_path = os.path.join(temp_dir, f"media_{post_id}")

        result = subprocess.run(
            ['npx', 'instagram-cli', 'saved', '--post-id', post_id, '--download', download_path, '-o', 'json'],
            capture_output=True,
            text=True,
            check=True
        )
        data = json.loads(result.stdout)

        if not data.get('ok'):
            return f"Error: {data.get('error', 'Unknown error')}"

        path = data['data'].get('path')
        if path and os.path.exists(path):
            return path # Gradio will render the path if we return a valid filepath for video/file output
        else:
             return "Download failed: File not found."

    except subprocess.CalledProcessError as e:
        return f"CLI Error: {e.stderr}"
    except Exception as e:
        return f"Error: {str(e)}"


with gr.Blocks(title="Instagram Saved Media Downloader") as demo:
    gr.Markdown("# Instagram Saved Media Downloader")
    gr.Markdown("Fetch your saved posts and download their videos/images.")

    with gr.Row():
        fetch_btn = gr.Button("Fetch Saved Posts")
        status_text = gr.Textbox(label="Status", interactive=False)

    posts_gallery = gr.Dataframe(
        headers=["Post ID", "Caption"],
        interactive=False,
        label="Saved Posts"
    )

    fetch_btn.click(fn=fetch_saved_posts, inputs=[], outputs=[status_text, posts_gallery])

    gr.Markdown("---")
    gr.Markdown("## Download Media")

    with gr.Row():
        post_id_input = gr.Textbox(label="Enter Post ID to Download")
        download_btn = gr.Button("Download")

    output_video = gr.Video(label="Downloaded Media")
    output_file = gr.File(label="File path")

    def handle_download(post_id):
        res = download_video(post_id)
        if isinstance(res, str) and (res.endswith('.mp4') or res.endswith('.mov')):
             return res, res
        elif isinstance(res, str) and (res.endswith('.jpg') or res.endswith('.png') or res.endswith('.jpeg') or res.endswith('.webp')):
             # We return as file since it might be an image, or we could use gr.Image
             return None, res
        else:
             # Just return it to the file component, gradio will handle unknown files well
             return None, res

    download_btn.click(fn=handle_download, inputs=[post_id_input], outputs=[output_video, output_file])

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)
