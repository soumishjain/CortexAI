export interface DocumentUploadResponse {
  document_id: string;
  filename: string;
  chunks_indexed: number;
  status: string;
}

export interface ImageResponse {
  conversation_id: string;
  image_id: string;
  filename: string;
  question: string;
  answer: string;
}