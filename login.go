package claudecli

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"slices"
	"time"
)

// Login is how the CLI is signed in, as the CLI itself reports it. It
// holds no credential and nothing that names the account: the CLI's
// report also carries an email address and an organization, which are
// not read.
type Login struct {
	// SignedIn is whether the CLI has a way to make requests.
	SignedIn bool
	// Method is the CLI's name for it: "claude.ai" for a Claude
	// account, "none" when it has none, and its own names for an API
	// key, a token or a cloud provider.
	Method string
	// Provider is who serves the requests: "firstParty" for
	// Anthropic, or the CLI's name for a cloud provider.
	Provider string
	// Plan is the Claude account's plan, when Method is a Claude
	// account and the CLI says.
	Plan string
}

// String says the login in a few words, for a host's status line.
func (l Login) String() string {
	switch {
	case !l.SignedIn:
		return "not signed in"
	case l.Method == "claude.ai" && l.Plan != "":
		return "Claude account, " + l.Plan + " plan"
	case l.Method == "claude.ai":
		return "Claude account"
	case l.Provider != "" && l.Provider != "firstParty":
		return l.Method + " (" + l.Provider + ")"
	}
	return l.Method
}

// Login asks the CLI how it is signed in (`claude auth status`). It
// makes no request of a model and starts no session, so a host can
// call it before the first request: to say which account the usage
// goes to, and to tell a user who is not signed in to run `claude auth
// login` before a turn fails on it.
func (m *Model) Login(ctx context.Context) (Login, error) {
	ctx, cancel := context.WithTimeout(ctx, 15*time.Second)
	defer cancel()
	work := filepath.Join(m.o.Dir, "cwd")
	if err := os.MkdirAll(work, 0o700); err != nil {
		return Login{}, err
	}
	cmd := exec.CommandContext(ctx, m.o.Command[0], append(slices.Clone(m.o.Command[1:]), "auth", "status", "--json")...)
	cmd.Env = childEnv(m.o)
	cmd.Dir = work
	// The CLI exits 1 when it is not signed in and still prints its
	// report, so the report is read whatever the exit.
	out, err := cmd.Output()
	var status struct {
		LoggedIn bool   `json:"loggedIn"`
		Method   string `json:"authMethod"`
		Provider string `json:"apiProvider"`
		Plan     string `json:"subscriptionType"`
	}
	if json.Unmarshal(out, &status) != nil {
		var exit *exec.ExitError
		if err != nil && !errors.As(err, &exit) {
			return Login{}, fmt.Errorf("claudecli: %s auth status: %w", m.o.Command[0], err)
		}
		return Login{}, fmt.Errorf("claudecli: the claude CLI did not say how it is signed in (auth status --json)")
	}
	return Login{SignedIn: status.LoggedIn, Method: status.Method, Provider: status.Provider, Plan: status.Plan}, nil
}
