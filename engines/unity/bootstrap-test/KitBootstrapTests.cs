// GameDevHub bootstrap test (engines/unity/bootstrap-test, installed by BOOTSTRAP.md step 6).
// Proves that the EditMode test assembly compiles, the runner finds it and the project filter
// "{{ENGINE_TEST_FILTER}}" selects it. No gameplay, no tuning values. Keep it as a runner smoke test
// or delete it once the project has real tests.
using NUnit.Framework;
using UnityEngine;

namespace {{ENGINE_TEST_FILTER}}.Bootstrap
{
    public class KitBootstrapTests
    {
        [Test]
        public void Runner_InEditMode_RunsInsideTheEditor()
        {
            Assert.That(Application.isEditor, Is.True);
        }
    }
}
