// queues/redis_client.go
package queues

import (
	"context"
	"encoding/json"
	"github.com/redis/go-redis/v9"
)

var ctx = context.Background()

// Shared job schema (same as Python OCRJob)
type Job struct {
	FileID string `json:"file_id"`
	Path   string `json:"path"`
}

// Redis client wrapper
type RedisClient struct {
	Client *redis.Client
	Queue  string
}

func NewRedisClient(addr, password string, db int, queue string) *RedisClient {
	rdb := redis.NewClient(&redis.Options{
		Addr:     addr,
		Password: password,
		DB:       db,
	})
	return &RedisClient{Client: rdb, Queue: queue}
}

func (r *RedisClient) PublishJob(job Job) error {
	data, err := json.Marshal(job)
	if err != nil {
		return err
	}
	return r.Client.RPush(ctx, r.Queue, data).Err()
}
