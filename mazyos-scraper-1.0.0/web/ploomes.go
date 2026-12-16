package web

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
)

func findPythonBinary() (string, error) {
	for _, name := range []string{"python", "python3", "py"} {
		if path, err := exec.LookPath(name); err == nil {
			return path, nil
		}
	}
	return "", errors.New("Python não encontrado no PATH do Windows")
}

func findPloomesScript() (string, error) {
	if custom := strings.TrimSpace(os.Getenv("PLOOMES_PYTHON_SCRIPT")); custom != "" {
		if _, err := os.Stat(custom); err == nil {
			return custom, nil
		}
	}

	rel := filepath.Join("scripts", "ploomes_qualify.py")
	candidates := []string{rel}
	if exe, err := os.Executable(); err == nil {
		exeCandidate := filepath.Join(filepath.Dir(exe), rel)
		if exeCandidate != rel {
			candidates = append(candidates, exeCandidate)
		}
	}

	for _, c := range candidates {
		if info, err := os.Stat(c); err == nil && !info.IsDir() {
			return c, nil
		}
	}
	return "", fmt.Errorf("script não encontrado em %s", rel)
}

func runPloomesPython(ctx context.Context, subcmd string, stdinBody []byte) ([]byte, error) {
	pyBin, err := findPythonBinary()
	if err != nil {
		return nil, err
	}
	scriptPath, err := findPloomesScript()
	if err != nil {
		return nil, err
	}

	cmd := exec.CommandContext(ctx, pyBin, scriptPath, subcmd) //nolint:gosec // local project script resolved from fixed relative path.
	cmd.Dir = filepath.Dir(filepath.Dir(scriptPath))
	cmd.Env = append(os.Environ(), "PYTHONUTF8=1", "PYTHONIOENCODING=utf-8")
	if stdinBody != nil {
		cmd.Stdin = bytes.NewReader(stdinBody)
	}

	var stdout, stderr bytes.Buffer
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr

	runErr := cmd.Run()
	out := bytes.TrimSpace(stdout.Bytes())

	if runErr != nil {
		// Se o script Python retornou um JSON de erro estruturado, extrai a mensagem amigável.
		var pyErr struct {
			Error string `json:"error"`
		}
		if len(out) > 0 && json.Unmarshal(out, &pyErr) == nil && pyErr.Error != "" {
			return nil, errors.New(pyErr.Error)
		}
		errMsg := strings.TrimSpace(stderr.String())
		if errMsg == "" {
			errMsg = runErr.Error()
		}
		return nil, fmt.Errorf("erro ao executar Python: %s", errMsg)
	}

	if len(out) == 0 {
		return nil, errors.New("o script Python retornou resposta vazia")
	}

	return out, nil
}

func (s *Server) apiPloomesStatus(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		renderJSON(w, http.StatusMethodNotAllowed, apiError{
			Code:    http.StatusMethodNotAllowed,
			Message: methodNotAllowedMessage,
		})
		return
	}

	out, err := runPloomesPython(r.Context(), "status", nil)
	if err != nil {
		renderJSON(w, http.StatusOK, map[string]any{
			"configured": false,
			"min_rating": 4.8,
			"engine":     "python",
			"error":      err.Error(),
		})
		return
	}

	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(http.StatusOK)
	_, _ = w.Write(out)
}

func (s *Server) apiPloomesSend(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		renderJSON(w, http.StatusMethodNotAllowed, apiError{
			Code:    http.StatusMethodNotAllowed,
			Message: methodNotAllowedMessage,
		})
		return
	}

	body, err := io.ReadAll(io.LimitReader(r.Body, 4<<20))
	if err != nil {
		renderJSON(w, http.StatusBadRequest, apiError{
			Code:    http.StatusBadRequest,
			Message: "Erro ao ler requisição: " + err.Error(),
		})
		return
	}

	out, err := runPloomesPython(r.Context(), "send", body)
	if err != nil {
		renderJSON(w, http.StatusBadGateway, apiError{
			Code:    http.StatusBadGateway,
			Message: err.Error(),
		})
		return
	}

	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(http.StatusOK)
	_, _ = w.Write(out)
}
