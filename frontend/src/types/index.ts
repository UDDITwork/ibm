// API Types

export interface Tenant {
  id: string;
  name: string;
  slug: string;
  settings: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface Project {
  id: string;
  tenant_id: string;
  user_id?: string;
  title: string;
  invention_title?: string;
  technology_domain?: string;
  status: 'draft' | 'in_progress' | 'review' | 'completed';
  vector_namespace?: string;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  sections: SectionStatusSummary[];
}

export interface SectionStatusSummary {
  section_type: string;
  status: string;
  current_version: number;
}

export interface Document {
  id: string;
  project_id: string;
  document_type: 'idf_pdf' | 'transcription_docx' | 'claims_doc';
  original_filename?: string;
  file_size?: number;
  mime_type?: string;
  has_extracted_text: boolean;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface Section {
  id: string;
  project_id: string;
  section_type: string;
  section_order: number;
  status: 'pending' | 'generating' | 'review' | 'approved' | 'rejected';
  current_version: number;
  created_at: string;
  updated_at: string;
  current_draft?: SectionDraft;
}

export interface SectionDraft {
  id: string;
  version: number;
  content: string;
  word_count?: number;
  paragraph_count?: number;
  review_status: 'pending' | 'passed' | 'failed';
  review_feedback: unknown[];
  compliance_score?: number;
  generated_by: string;
  reviewed_by?: string;
  created_at: string;
  review_results: ReviewResult[];
}

export interface ReviewResult {
  id: string;
  rule_category: string;
  rule_name: string;
  status: 'passed' | 'failed' | 'warning';
  details: Record<string, unknown>;
  location_start?: number;
  location_end?: number;
  suggestion?: string;
  created_at: string;
}

export interface ChatMessage {
  content: string;
  context?: Record<string, unknown>;
}

export interface ChatResponse {
  message: string;
  message_type: 'assistant' | 'system' | 'error';
  actions: ChatAction[];
  section_content?: string;
  section_type?: string;
  review_results?: unknown[];
  metadata: Record<string, unknown>;
  timestamp: string;
}

export interface ChatAction {
  action_type: 'generate_section' | 'approve_section' | 'regenerate_section' | 'upload_document';
  label: string;
  params: Record<string, unknown>;
}

export interface SectionGenerateResponse {
  section_id: string;
  section_type: string;
  status: string;
  content: string;
  review_status: string;
  compliance_score?: number;
  violations: ReviewResult[];
  attempts: number;
  message: string;
}

// Section types
export const SECTION_TYPES = [
  'background',
  'summary',
  'brief_description_drawings',
  'technical_problems',
  'technical_advantages',
  'summary_paraphrasing',
  'figure_2_diagram',
  'figure_2_introduction',
  'figure_2_enablement',
  'scenario_diagram_generation',
  'scenario_diagram_introduction',
  'scenario_diagram_enablement',
  'flowchart_generation',
  'abstract',
] as const;

export type SectionType = typeof SECTION_TYPES[number];

// Section display names
export const SECTION_DISPLAY_NAMES: Record<string, string> = {
  background: 'Background',
  summary: 'Summary',
  brief_description_drawings: 'Brief Description of Drawings',
  technical_problems: 'Technical Problems',
  technical_advantages: 'Technical Advantages',
  summary_paraphrasing: 'Summary Paraphrasing',
  figure_2_diagram: 'Figure 2 Diagram',
  figure_2_introduction: 'Figure 2 Introduction',
  figure_2_enablement: 'Figure 2 Enablement',
  scenario_diagram_generation: 'Scenario Diagrams',
  scenario_diagram_introduction: 'Scenario Introduction',
  scenario_diagram_enablement: 'Scenario Enablement',
  flowchart_generation: 'Flowcharts',
  abstract: 'Abstract',
};
