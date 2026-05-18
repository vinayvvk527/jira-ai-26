export type AssigneeType = 'dev' | 'qa' | 'design' | 'devops';
export type Severity = 'low' | 'medium' | 'high' | 'critical';

export interface Story {
  id: string;
  title: string;
  description: string;
  acceptance_criteria: string[];
  story_points: number;
}

export interface Task {
  id: string;
  title: string;
  description: string;
  assignee_type: AssigneeType;
  parent_story_id?: string | null;
  estimate_hours: number;
}

export interface Bug {
  id: string;
  title: string;
  description: string;
  severity: Severity;
  steps_to_reproduce: string[];
  expected_behavior: string;
  actual_behavior: string;
}

export interface Breakdown {
  project_name: string;
  summary: string;
  stories: Story[];
  tasks: Task[];
  bugs: Bug[];
}

export interface BreakdownRequest {
  project_name: string;
  requirements: string;
  extra_context?: string;
}
