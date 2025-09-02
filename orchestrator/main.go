package main

import (
	"fmt"
	"io/fs"
	"log"
	"net/http"
	"os"
	"path/filepath"

	"gopkg.in/yaml.v3"
)

type Config struct {
	Redis struct {
		Addr     string `yaml:"addr"`
		Password string `yaml:"password"`
		DB       int    `yaml:"db"`
	} `yaml:"redis"`

	Jobs struct {
		QueueName  string `yaml:"queue_name"`
		ScanFolder string `yaml:"scan_folder"`
	} `yaml:"jobs"`
}

func loadConfig(path string) (*Config, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var cfg Config
	if err := yaml.Unmarshal(data, &cfg); err != nil {
		return nil, err
	}
	return &cfg, nil
}

func ensureFolder(path string) error {
	if _, err := os.Stat(path); os.IsNotExist(err) {
		return os.MkdirAll(path, os.ModePerm)
	}
	return nil
}

func runScanner(cfg *Config, client *RedisClient) {
	// Scan and push jobs
	err := filepath.WalkDir(cfg.Jobs.ScanFolder, func(path string, d fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if !d.IsDir() {
			job := Job{
				FileID: generateFileID(),
				Path:   path,
			}
			return client.PublishJob(job)
		}
		return nil
	})
	if err != nil {
		panic(err)
	}
	fmt.Println("✅ Scanned folder and queued all files.")
}

// ---- CORS Middleware ----
func withCORS(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Access-Control-Allow-Origin", "*") // allow all origins (for dev)
		w.Header().Set("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
		w.Header().Set("Access-Control-Allow-Headers", "Content-Type, Authorization")

		// Handle preflight OPTIONS request
		if r.Method == "OPTIONS" {
			w.WriteHeader(http.StatusOK)
			return
		}

		next.ServeHTTP(w, r)
	})
}

func runServer(cfg *Config, client *RedisClient) {
	mux := http.NewServeMux()
	mux.Handle("/upload", withCORS(http.HandlerFunc(uploadHandler(client, cfg.Jobs.ScanFolder))))
	mux.Handle("/healthz", withCORS(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(http.StatusOK)
		w.Write([]byte(`{"status":"ok"}`))
	})))

	fmt.Println("🚀 Server running at http://localhost:8080")
	log.Fatal(http.ListenAndServe(":8080", mux))
}

func main() {
	cfg, err := loadConfig("config.yaml")
	if err != nil {
		panic(err)
	}

	if err := ensureFolder(cfg.Jobs.ScanFolder); err != nil {
		panic(err)
	}

	client := NewRedisClient(cfg.Redis.Addr, cfg.Redis.Password, cfg.Redis.DB, cfg.Jobs.QueueName)

	// --- CHOOSE MODE ---
	// Comment out whichever one you don’t need for now:

	// 1. Run scanner once:
	// runScanner(cfg, client)

	// 2. Run server (upload + healthz):
	runServer(cfg, client)
}
