// mitigates: MITIG1
it.skipIf(process.env.CI)(`skips ${"in CI"}`, () => {});
