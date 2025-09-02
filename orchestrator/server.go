package main

import (
	"encoding/json"
	"io"
	"mime/multipart"
	"net/http"
	"os"
	"path/filepath"
)

func uploadHandler(client *RedisClient, uploadDir string) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		err := r.ParseMultipartForm(50 << 20) // 50 MB max
		if err != nil {
			http.Error(w, `{"status":"failed"}`, http.StatusBadRequest)
			return
		}

		var queued int

		// Case 1: Check for single-file "file"
		if files, ok := r.MultipartForm.File["file"]; ok {
			for _, header := range files {
				if _, err := saveAndQueueFile(client, uploadDir, header); err == nil {
					queued++
				}
			}
		}

		// Case 2: Check for multi-file "files"
		if files, ok := r.MultipartForm.File["files"]; ok {
			for _, header := range files {
				if _, err := saveAndQueueFile(client, uploadDir, header); err == nil {
					queued++
				}
			}
		}

		if queued == 0 {
			http.Error(w, `{"status":"failed"}`, http.StatusBadRequest)
			return
		}

		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(map[string]string{
			"status": "queued",
		})
	}
}


func saveAndQueueFile(client *RedisClient, uploadDir string, header *multipart.FileHeader) (Job, error) {
	file, err := header.Open()
	if err != nil {
		return Job{}, err
	}
	defer file.Close()

	// Ensure folder exists
	if _, err := os.Stat(uploadDir); os.IsNotExist(err) {
		os.MkdirAll(uploadDir, 0755)
	}

	// Save uploaded file
	savePath := filepath.Join(uploadDir, header.Filename)
	dst, err := os.Create(savePath)
	if err != nil {
		return Job{}, err
	}
	defer dst.Close()
	io.Copy(dst, file)

	// Publish job to Redis
	job := Job{
		FileID: generateFileID(),
		Path:   savePath,
	}
	if err := client.PublishJob(job); err != nil {
		return Job{}, err
	}
	return job, nil
}
