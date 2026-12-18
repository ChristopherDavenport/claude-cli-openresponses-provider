package claudecli

import (
	"context"
	"slices"
	"strings"
	"testing"
	"time"

	"github.com/ChristopherDavenport/openresponses"
)

// A late output is presented as a user message (the CLI takes one
// result per call): see openresponses.Present.

// lateTurn runs a call to alpha, answers it with an interim output and
// returns the model, the input so far, the call's id and the index the
// late output will take.
func lateTurn(t *testing.T) (*Model, *[]string, openresponses.Items, string) {
	t.Helper()
	m, logs := newModel(t)
	resp, input := ask(t, m, request(openresponses.UserText("call alpha")))
	calls := resp.FunctionCalls()
	if len(calls) != 1 {
		t.Fatalf("calls = %+v", calls)
	}
	id := calls[0].CallID
	input = append(input, openresponses.MarkInterim(openresponses.NewFunctionCallOutput(id, "started"), "job-1"))
	resp, input = ask(t, m, request(input...))
	if got := text(resp); got != "got: started" {
		t.Fatalf("text = %q", got)
	}
	return m, logs, input, id
}

func lateOut(id, body string) *openresponses.FunctionCallOutput {
	return openresponses.MarkLate(openresponses.NewFunctionCallOutput(id, body), openresponses.LateCompleted, "job-1")
}

func presentations(t *testing.T, resp *openresponses.Response) []openresponses.Presentation {
	t.Helper()
	ps, err := openresponses.ResponsePresentations(resp)
	if err != nil {
		t.Fatal(err)
	}
	return ps
}

func TestLateOutputIsPresentedAsAUserTurn(t *testing.T) {
	m, logs, input, id := lateTurn(t)
	conv := m.convs[0]
	late := lateOut(id, "all done")
	resp, _ := ask(t, m, request(append(slices.Clone(input), late)...))
	frame := openresponses.DefaultLateFrame(late)[0].(*openresponses.Message).Text()
	if got := text(resp); got != "unknown command: "+frame {
		t.Fatalf("the CLI was sent %q, want the default frame %q", got, frame)
	}
	ps := presentations(t, resp)
	if len(ps) != 1 || ps[0].By != Issuer || !slices.Equal(ps[0].Of, []int{len(input)}) || len(ps[0].Items) != 1 {
		t.Fatalf("presentations = %#v", ps)
	}
	if len(m.convs) != 1 || m.convs[0] != conv || logged(logs, "no CLI session continues") {
		t.Errorf("the live session was not continued: %d sessions, %v", len(m.convs), *logs)
	}
}

func TestLateOutputOfferIsUsed(t *testing.T) {
	m, _, input, id := lateTurn(t)
	req := request(append(slices.Clone(input), lateOut(id, "all done"))...)
	req = openresponses.WithOffers(req, []openresponses.Presentation{{Of: []int{len(input)}, Items: openresponses.Items{openresponses.UserText("offered words")}}})
	resp, _ := ask(t, m, req)
	if got := text(resp); got != "unknown command: offered words" {
		t.Fatalf("text = %q", got)
	}
	ps := presentations(t, resp)
	if len(ps) != 1 || ps[0].By != Issuer || !slices.Equal(ps[0].Of, []int{len(input)}) {
		t.Fatalf("presentations = %#v", ps)
	}
}

func TestHandedBackPresentationContinuesTheSession(t *testing.T) {
	m, logs, input, id := lateTurn(t)
	conv := m.convs[0]
	req := openresponses.WithOffers(request(append(slices.Clone(input), lateOut(id, "all done"))...), []openresponses.Presentation{{Of: []int{len(input)}, Items: openresponses.Items{openresponses.UserText("offered words")}}})
	resp, next := ask(t, m, req)
	ps := presentations(t, resp)

	// The client hands the presentation back, offer gone: the same text
	// is sent again, nothing new is reported and the session goes on.
	req = request(append(next, openresponses.UserText("say hi"))...)
	resp, _ = ask(t, m, openresponses.WithPresentations(req, ps))
	if got := text(resp); got != "hi" {
		t.Fatalf("text = %q", got)
	}
	if got := presentations(t, resp); len(got) != 0 {
		t.Errorf("reported %#v, want none", got)
	}
	if _, ok := resp.Extra[openresponses.MemberPresentations]; ok {
		t.Errorf("extra = %v", resp.Extra)
	}
	if len(m.convs) != 1 || m.convs[0] != conv || logged(logs, "no CLI session continues") {
		t.Errorf("the session was not continued: %d sessions, %v", len(m.convs), *logs)
	}
}

// A client that offered a frame and does not hand the presentation
// back gets the default frame in its place: the earlier part of the
// conversation differs, so the session is rebuilt; nothing fails.
func TestForgottenPresentationRebuilds(t *testing.T) {
	m, logs, input, id := lateTurn(t)
	req := openresponses.WithOffers(request(append(slices.Clone(input), lateOut(id, "all done"))...), []openresponses.Presentation{{Of: []int{len(input)}, Items: openresponses.Items{openresponses.UserText("offered words")}}})
	_, next := ask(t, m, req)
	resp, _ := ask(t, m, request(append(next, openresponses.UserText("say hi"))...))
	if got := text(resp); got != "hi" {
		t.Fatalf("text = %q", got)
	}
	if !logged(logs, "no CLI session continues") {
		t.Errorf("no rebuild: %v", *logs)
	}
}

// Without an offer the default frame is deterministic: a client that
// hands nothing back still continues the session.
func TestDefaultFrameIsStableAcrossRequests(t *testing.T) {
	m, logs, input, id := lateTurn(t)
	resp, next := ask(t, m, request(append(slices.Clone(input), lateOut(id, "all done"))...))
	if len(presentations(t, resp)) != 1 {
		t.Fatal("no presentation")
	}
	resp, _ = ask(t, m, request(append(next, openresponses.UserText("say hi"))...))
	if got := text(resp); got != "hi" {
		t.Fatalf("text = %q", got)
	}
	if len(presentations(t, resp)) != 1 {
		t.Errorf("the default frame is made again each request and reported again")
	}
	if logged(logs, "no CLI session continues") {
		t.Errorf("the session was rebuilt: %v", *logs)
	}
}

func TestPresentationsOnEveryEvent(t *testing.T) {
	m, _, input, id := lateTurn(t)
	var carried, terminal int
	sink := openresponses.EventSinkFunc(func(ev openresponses.StreamEvent) error {
		var r *openresponses.Response
		switch e := ev.(type) {
		case *openresponses.ResponseCreatedEvent:
			r = e.Response
		default:
			if tr, ok := openresponses.TerminalResponse(ev); ok {
				r = tr
				terminal++
			}
		}
		if r != nil {
			if ps, _ := openresponses.ResponsePresentations(r); len(ps) == 1 {
				carried++
			}
		}
		return nil
	})
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	if err := m.CreateStream(ctx, request(append(slices.Clone(input), lateOut(id, "all done"))...), sink); err != nil {
		t.Fatal(err)
	}
	if terminal != 1 || carried != 2 {
		t.Errorf("terminal events %d, events carrying the presentation %d, want 1 and 2 (created, terminal)", terminal, carried)
	}
}

func TestNoLateOutputNoMember(t *testing.T) {
	m, _ := newModel(t)
	resp, _ := ask(t, m, request(openresponses.UserText("say hi")))
	if _, ok := resp.Extra[openresponses.MemberPresentations]; ok {
		t.Errorf("extra = %v", resp.Extra)
	}
}

func TestMalformedPresentationMemberIsRefusedBeforeTheCLI(t *testing.T) {
	for _, member := range []string{openresponses.MemberOffers, openresponses.MemberPresentations} {
		m, _ := newModel(t)
		req := request(openresponses.UserText("say hi"))
		req.Extra = map[string]any{member: "nonsense"}
		_, err := openresponses.CollectStream(context.Background(), m, req)
		if err == nil || !strings.Contains(err.Error(), member) {
			t.Errorf("%s: err = %v", member, err)
		}
		if len(m.convs) != 0 {
			t.Errorf("%s: a process was started", member)
		}
	}
	// An out-of-range position is refused too.
	m, _ := newModel(t)
	req := openresponses.WithOffers(request(openresponses.UserText("say hi")), []openresponses.Presentation{{Of: []int{5}, Items: openresponses.Items{}}})
	if _, err := openresponses.CollectStream(context.Background(), m, req); err == nil || len(m.convs) != 0 {
		t.Errorf("err = %v, %d sessions", err, len(m.convs))
	}
}

// A late output that is its call's only output answers the pending
// call as an ordinary output does.
func TestSoleLateOutputAnswersThePendingCall(t *testing.T) {
	m, _ := newModel(t)
	resp, input := ask(t, m, request(openresponses.UserText("call alpha")))
	id := resp.FunctionCalls()[0].CallID
	resp, _ = ask(t, m, request(append(input, lateOut(id, "result-A"))...))
	if got := text(resp); got != "got: result-A" {
		t.Errorf("text = %q", got)
	}
	if len(presentations(t, resp)) != 0 {
		t.Errorf("reported %#v", presentations(t, resp))
	}
	if len(m.convs) != 1 {
		t.Errorf("%d sessions", len(m.convs))
	}
}

// The interim and late members are not part of what is sent or of a
// fingerprint.
func TestLateMembersAreNotFingerprinted(t *testing.T) {
	plain := openresponses.NewFunctionCallOutput("c1", "text")
	for _, o := range []*openresponses.FunctionCallOutput{openresponses.MarkInterim(plain, "j"), lateOut("c1", "text")} {
		a := significant(openresponses.Items{plain})
		b := significant(openresponses.Items{o})
		if a[0].fp != b[0].fp {
			t.Errorf("fingerprint %q differs from %q", b[0].fp, a[0].fp)
		}
	}
	m, _ := newModel(t)
	resp, input := ask(t, m, request(openresponses.UserText("call alpha")))
	id := resp.FunctionCalls()[0].CallID
	resp, _ = ask(t, m, request(append(input, openresponses.MarkInterim(openresponses.NewFunctionCallOutput(id, "plain words"), "j"))...))
	if got := text(resp); got != "got: plain words" {
		t.Errorf("text = %q", got)
	}
}

// A late output while another call is pending: the framed message is a
// user message, and a session waiting on a call continues only from
// that call's output, so the request starts a session of its own.
func TestLateOutputWhileAnotherCallPends(t *testing.T) {
	m, logs := newModel(t)
	resp, input := ask(t, m, request(openresponses.UserText("call2")))
	calls := resp.FunctionCalls()
	if len(calls) != 2 {
		t.Fatalf("calls = %+v", calls)
	}
	input = append(input, openresponses.NewFunctionCallOutput(calls[0].CallID, "ra"), lateOut(calls[0].CallID, "late-a"))
	resp, _ = ask(t, m, request(input...))
	if !strings.Contains(text(resp), "late-a") {
		t.Errorf("text = %q", text(resp))
	}
	if !logged(logs, "no CLI session continues") {
		t.Errorf("logs = %v", *logs)
	}
}

// An extension item of a namespaced type (agenttool:event) is replaced
// by an offer or a presentation, or refused: the CLI cannot take it.
func extItem() *openresponses.UnknownItem {
	return &openresponses.UnknownItem{Type: "agenttool:event", ID: "ev1", Status: openresponses.StatusCompleted, Raw: []byte(`{"type":"agenttool:event","id":"ev1","name":"x"}`)}
}

func TestUncoveredExtensionItemIsRefused(t *testing.T) {
	m, _ := newModel(t)
	_, err := openresponses.CollectStream(context.Background(), m, request(openresponses.UserText("say hi"), extItem(), openresponses.UserText("say hi")))
	if err == nil || !strings.Contains(err.Error(), "input[1].type") || !strings.Contains(err.Error(), "agenttool:event") {
		t.Fatalf("err = %v", err)
	}
	if len(m.convs) != 0 {
		t.Errorf("a process was started")
	}
}

func TestCoveredExtensionItemIsPresented(t *testing.T) {
	m, _ := newModel(t)
	req := openresponses.WithOffers(request(extItem(), openresponses.UserText("echo")), []openresponses.Presentation{{Of: []int{0}, Items: openresponses.Items{openresponses.UserText("event happened")}}})
	resp, next := ask(t, m, req)
	if got := text(resp); got != "event happened"+"echo" {
		t.Fatalf("text = %q", got)
	}
	ps := presentations(t, resp)
	if len(ps) != 1 || ps[0].By != Issuer || !slices.Equal(ps[0].Of, []int{0}) {
		t.Fatalf("presentations = %#v", ps)
	}
	// Handed back: the same text, nothing reported.
	req = openresponses.WithPresentations(request(append(next, openresponses.UserText("say hi"))...), ps)
	resp, _ = ask(t, m, req)
	if got := text(resp); got != "hi" || len(presentations(t, resp)) != 0 {
		t.Errorf("text = %q, presentations = %#v", got, presentations(t, resp))
	}
}

func TestForeignRecordIsStillLeftOut(t *testing.T) {
	m, _ := newModel(t)
	foreign := &openresponses.UnknownItem{Type: "openai.web_search_call", ID: "w1", Status: openresponses.StatusCompleted, Raw: []byte(`{"type":"openai.web_search_call","id":"w1","openresponses-experimental.issuer":"openai"}`)}
	resp, _ := ask(t, m, request(foreign, openresponses.UserText("say hi")))
	if got := text(resp); got != "hi" {
		t.Errorf("text = %q", got)
	}
}
