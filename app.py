from flask import Flask, request, jsonify
from youtube_transcript_api import YouTubeTranscriptApi
import re

app = Flask(__name__)

def extract_video_id(url_or_id: str) -> str:
    """Accept a full YouTube URL or a bare video ID."""
    m = re.search(r'[?&]v=([A-Za-z0-9_-]{11})', url_or_id)
    if m:
        return m.group(1)
    m = re.search(r'youtu\.be/([A-Za-z0-9_-]{11})', url_or_id)
    if m:
        return m.group(1)
    if re.match(r'^[A-Za-z0-9_-]{11}$', url_or_id):
        return url_or_id
    return url_or_id

@app.route('/transcript', methods=['GET'])
def get_transcript():
    video_input = request.args.get('videoId', '').strip()
    if not video_input:
        return jsonify({'error': 'videoId parameter required'}), 400

    video_id = extract_video_id(video_input)
    max_chars = int(request.args.get('maxChars', 5000))

    try:
        api = YouTubeTranscriptApi()
        fetched = api.fetch(video_id)
        segments = list(fetched)

        # Join all text segments into a clean paragraph
        text = ' '.join(s.text.replace('\n', ' ') for s in segments)

        # Clean up HTML entities and extra whitespace
        text = re.sub(r'&amp;', '&', text)
        text = re.sub(r'&lt;', '<', text)
        text = re.sub(r'&gt;', '>', text)
        text = re.sub(r'&#39;', "'", text)
        text = re.sub(r'&quot;', '"', text)
        text = re.sub(r'&#\d+;', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()

        if len(text) > max_chars:
            text = text[:max_chars] + '...'

        return jsonify({
            'videoId': video_id,
            'transcript': text,
            'segments': len(segments)
        })

    except Exception as e:
        return jsonify({
            'videoId': video_id,
            'error': str(e),
            'transcript': f'Transcript unavailable: {str(e)}'
        }), 200  # Return 200 so n8n doesn't error out


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
