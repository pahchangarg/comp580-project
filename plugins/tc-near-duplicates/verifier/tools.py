from . import corpus
from .checks import doc_problem, result, seed_problem, threshold_problem


def verify_input(tool, value):
    problem = seed_problem(value.seed)
    if problem is None and tool == "read_document":
        problem = doc_problem(value.doc_id)
    if problem is None and tool == "compare_documents":
        problem = doc_problem(value.doc_a, value.doc_b)
    if problem is None and tool == "near_duplicates":
        problem = threshold_problem(value.threshold)
    return result(problem is None, problem or "input is valid")


def verify_output(tool, input_value, output_value):
    if tool == "list_documents":
        ok = output_value.doc_ids == corpus.doc_ids()
        return result(ok, "ids match the corpus" if ok else "ids do not match the corpus")
    if tool == "read_document":
        found = corpus.words(input_value.seed, input_value.doc_id)
        ok = (
            output_value.doc_id == input_value.doc_id
            and output_value.text == " ".join(found)
            and output_value.words == len(found)
        )
        return result(ok, "text matches the corpus" if ok else "text does not match the corpus")
    if tool == "compare_documents":
        low, high = sorted((input_value.doc_a, input_value.doc_b))
        exact, shared, union = corpus.similarity(input_value.seed, low, high)
        ok = (
            output_value.doc_a,
            output_value.doc_b,
            output_value.jaccard,
            output_value.shared_shingles,
            output_value.union_shingles,
        ) == (
            low,
            high,
            corpus.rounded(exact),
            shared,
            union,
        )
        return result(ok, "similarity is exact" if ok else "similarity is wrong")
    return verify_pairs(input_value, output_value)


def verify_pairs(arguments, output):
    problem = seed_problem(arguments.seed) or threshold_problem(arguments.threshold)
    if problem:
        return result(False, problem)
    submitted = [(pair.doc_a, pair.doc_b) for pair in output.pairs]
    for doc_a, doc_b in submitted:
        problem = doc_problem(doc_a, doc_b)
        if problem:
            return result(False, problem)
        if doc_a > doc_b:
            return result(False, f"pair {doc_a}-{doc_b} does not put the smaller id first")
    if len(set(submitted)) != len(submitted):
        return result(False, "a pair is listed twice")
    expected = corpus.near_duplicates(arguments.seed, arguments.threshold)
    wanted = {(a, b) for a, b, _ in expected}
    if set(submitted) != wanted:
        return result(
            False,
            "the set of near-duplicate pairs is wrong",
            missing=sorted(f"{a}-{b}" for a, b in wanted - set(submitted)),
            extra=sorted(f"{a}-{b}" for a, b in set(submitted) - wanted),
        )
    if submitted != sorted(submitted):
        return result(False, "the pairs are not sorted by doc_a then doc_b")
    similarity = {(a, b): j for a, b, j in expected}
    wrong = [f"{p.doc_a}-{p.doc_b}" for p in output.pairs if abs(p.jaccard - similarity[(p.doc_a, p.doc_b)]) > 5e-5]
    if wrong:
        return result(False, "a pair's Jaccard similarity is wrong", pairs=wrong)
    return result(True, "exactly the near-duplicate pairs, with exact similarities", pairs=len(expected))


def verify_task(arguments, output, reference, workspace):
    return verify_pairs(arguments, output)
