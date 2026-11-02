import '../data/local_database.dart';
import '../models/ngo.dart';

/// Student-support NGOs and the programmes they run (scholarships, free
/// coaching, mentoring, skill training).
class NgoService {
  final LocalDatabase _db;

  NgoService(this._db);

  /// NGOs by name. [state] keeps NGOs that work there or nationally; [kind]
  /// limits to `scholarship`, `coaching`, `counselling`, `skill` or `mixed`.
  Future<List<Ngo>> ngos({String? state, String? kind}) =>
      _db.getNgos(state: state, kind: kind);

  /// The programmes one NGO runs.
  Future<List<NgoProgramme>> programmesForNgo(int ngoId) =>
      _db.getNgoProgrammes(ngoId);

  /// Programmes linked to a career node. Node ids are strings in the app's
  /// models; a non-numeric id has no programmes.
  Future<List<NgoProgramme>> programmesForNode(String nodeId) async {
    final id = int.tryParse(nodeId);
    if (id == null) return const [];
    return _db.getNgoProgrammesForNode(id);
  }

  /// Only the scholarships linked to a career node.
  Future<List<NgoProgramme>> scholarshipsForNode(String nodeId) async {
    final programmes = await programmesForNode(nodeId);
    return programmes
        .where((programme) => programme.type == 'scholarship')
        .toList(growable: false);
  }
}
