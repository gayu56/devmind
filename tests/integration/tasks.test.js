// Integration tests for /api/tasks and /api/tasks/{task_id}/artifacts

const request = require('supertest');
const app = require('../app'); // Adjust the path as necessary

describe('Integration Tests for /api/tasks', () => {
  it('should return tasks successfully (happy path)', async () => {
    const response = await request(app).get('/api/tasks');
    expect(response.status).toBe(200);
    expect(Array.isArray(response.body)).toBe(true);
  });

  it('should handle errors when fetching tasks (failure path)', async () => {
    // Simulate a failure (e.g., database down)
    jest.spyOn(TaskModel, 'find').mockImplementationOnce(() => {
      throw new Error('Database error');
    });

    const response = await request(app).get('/api/tasks');
    expect(response.status).toBe(500);
    expect(response.body.message).toBe('Database error');
  });
});

describe('Integration Tests for /api/tasks/{task_id}/artifacts', () => {
  it('should return artifacts for a task successfully (happy path)', async () => {
    const taskId = 1; // Use a valid task ID
    const response = await request(app).get(`/api/tasks/${taskId}/artifacts`);
    expect(response.status).toBe(200);
    expect(Array.isArray(response.body)).toBe(true);
  });

  it('should handle errors when fetching artifacts (failure path)', async () => {
    const taskId = 999; // Use an invalid task ID
    const response = await request(app).get(`/api/tasks/${taskId}/artifacts`);
    expect(response.status).toBe(404);
    expect(response.body.message).toBe('Task not found');
  });
});